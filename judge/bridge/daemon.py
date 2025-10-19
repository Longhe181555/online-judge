import logging
import signal
import threading
from functools import partial

from django.conf import settings

from judge.bridge.django_handler import DjangoHandler
from judge.bridge.judge_handler import JudgeHandler
from judge.bridge.judge_list import JudgeList
from judge.bridge.server import Server
from judge.models import Judge, Submission

logger = logging.getLogger('judge.bridge')


def reset_judges():
    Judge.objects.update(online=False, ping=None, load=None)


def judge_daemon():
    reset_judges()
    Submission.objects.filter(status__in=Submission.IN_PROGRESS_GRADING_STATUS) \
        .update(status='IE', result='IE', error=None)
    judges = JudgeList()

    # Log the addresses we're about to bind so container logs show startup info
    try:
        # Also print to stdout so Docker logs always show something even when
        # Django logging config doesn't route INFO to the console.
        print(f"Starting judge bridge; judge-side={settings.BRIDGED_JUDGE_ADDRESS} django-side={settings.BRIDGED_DJANGO_ADDRESS}")
        logger.info('Starting judge bridge; judge-side=%s django-side=%s',
                    settings.BRIDGED_JUDGE_ADDRESS, settings.BRIDGED_DJANGO_ADDRESS)

        judge_server = Server(settings.BRIDGED_JUDGE_ADDRESS, partial(JudgeHandler, judges=judges))
        django_server = Server(settings.BRIDGED_DJANGO_ADDRESS, partial(DjangoHandler, judges=judges))

        threading.Thread(target=django_server.serve_forever, name='bridge-django-listener').start()
        threading.Thread(target=judge_server.serve_forever, name='bridge-judge-listener').start()
        print('Judge bridge listeners started')
        logger.info('Judge bridge listeners started')
    except Exception:
        logger.exception('Failed to start judge bridge listeners')
        raise

    stop = threading.Event()

    def signal_handler(signum, _):
        logger.info('Exiting due to %s', signal.Signals(signum).name)
        stop.set()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGQUIT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        stop.wait()
    finally:
        django_server.shutdown()
        judge_server.shutdown()
