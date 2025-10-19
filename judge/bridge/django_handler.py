import json
import logging
import struct

from django import db

from judge.bridge.base_handler import Disconnect, ZlibPacketHandler

logger = logging.getLogger('judge.bridge')
size_pack = struct.Struct('!I')


class DjangoHandler(ZlibPacketHandler):
    def __init__(self, request, client_address, server, judges):
        super().__init__(request, client_address, server)

        self.handlers = {
            'submission-request': self.on_submission,
            'terminate-submission': self.on_termination,
            'disconnect-judge': self.on_disconnect_request,
            'disable-judge': self.on_disable_judge,
        }
        self.judges = judges

    def send(self, data):
        super().send(json.dumps(data, separators=(',', ':')))

    def on_packet(self, packet):
        packet = json.loads(packet)
        # Development debug: log packet name and submission id (if present)
        try:
            pname = packet.get('name')
            sid = packet.get('submission-id')
            # Also print to stdout for developer visibility inside containers
            if sid is not None:
                msg = f"Django-facing packet received: {pname} (submission-id={sid}) from {self.client_address}"
                print(msg)
                logger.info(msg)
            else:
                msg = f"Django-facing packet received: {pname} from {self.client_address}"
                print(msg)
                logger.info(msg)
        except Exception:
            logger.exception('Error while logging incoming packet')

        try:
            # Additional detailed debug for submission-request packets
            if packet.get('name') == 'submission-request':
                try:
                    logger.debug('Submission request details: problem=%s language=%s judge-id=%s priority=%s',
                                 packet.get('problem-id'), packet.get('language'), packet.get('judge-id'), packet.get('priority'))
                except Exception:
                    logger.exception('Failed to log submission-request details')

            result = self.handlers.get(packet.get('name', None), self.on_malformed)(packet)
        except Exception:
            logger.exception('Error in packet handling (Django-facing)')
            result = {'name': 'bad-request'}
        self.send(result)
        raise Disconnect()

    def on_submission(self, data):
        id = data['submission-id']
        problem = data['problem-id']
        language = data['language']
        source = data['source']
        judge_id = data['judge-id']
        priority = data['priority']
        if not self.judges.check_priority(priority):
            return {'name': 'bad-request'}
        self.judges.judge(id, problem, language, source, judge_id, priority)
        return {'name': 'submission-received', 'submission-id': id}

    def on_termination(self, data):
        return {'name': 'submission-received', 'judge-aborted': self.judges.abort(data['submission-id'])}

    def on_disconnect_request(self, data):
        judge_id = data['judge-id']
        force = data['force']
        self.judges.disconnect(judge_id, force=force)

    def on_disable_judge(self, data):
        judge_id = data['judge-id']
        is_disabled = data['is-disabled']
        self.judges.update_disable_judge(judge_id, is_disabled)

    def on_malformed(self, packet):
        logger.error('Malformed packet: %s', packet)

    def on_cleanup(self):
        db.connection.close()
