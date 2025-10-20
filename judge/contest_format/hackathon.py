from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db.models import Max
from django.template.defaultfilters import floatformat
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _, gettext_lazy

from judge.contest_format.base import BaseContestFormat
from judge.contest_format.registry import register_contest_format
from judge.utils.timedelta import nice_repr


@register_contest_format('hackathon')
class HackathonContestFormat(BaseContestFormat):
    name = gettext_lazy('Hackathon')
    config_defaults = {
        'team_size': 4,
        'milestone_weight': 0.7,  # 70% milestone completion, 30% final submission
        'innovation_bonus': 20,
        'time_bonus_hours': 12,  # Bonus points for early submissions within 12 hours
    }
    config_validators = {
        'team_size': lambda x: 1 <= x <= 10,
        'milestone_weight': lambda x: 0.0 <= x <= 1.0,
        'innovation_bonus': lambda x: x >= 0,
        'time_bonus_hours': lambda x: x >= 0,
    }
    """
        team_size: Maximum number of team members allowed. Defaults to 4.
        milestone_weight: Weight of milestone scoring vs final submission (0.0-1.0). Defaults to 0.7.
        innovation_bonus: Bonus points for innovative solutions. Defaults to 20.
        time_bonus_hours: Hours before end to award time bonus points. Defaults to 12.
    """

    @classmethod
    def validate(cls, config):
        if config is None:
            return

        if not isinstance(config, dict):
            raise ValidationError('Hackathon contest expects no config or dict as config')

        for key, value in config.items():
            if key not in cls.config_defaults:
                raise ValidationError('unknown config key "%s"' % key)
            if not isinstance(value, type(cls.config_defaults[key])):
                raise ValidationError('invalid type for config key "%s"' % key)
            if not cls.config_validators[key](value):
                raise ValidationError('invalid value "%s" for config key "%s"' % (value, key))

    def __init__(self, contest, config):
        self.config = self.config_defaults.copy()
        self.config.update(config or {})
        self.contest = contest

    def update_participation(self, participation):
        """
        For now, use simplified scoring similar to default format.
        Later this will be extended for team-based and milestone scoring.
        """
        cumtime = 0
        points = 0
        format_data = {}

        # Get the user's best submission for each problem
        for result in participation.submissions.values('problem_id').annotate(
                time=Max('submission__date'), points=Max('points'),
        ):
            dt = (result['time'] - participation.start).total_seconds()
            if result['points']:
                cumtime += dt
                
                # Apply time bonus if submitted early
                hours_before_end = (participation.end_time - result['time']).total_seconds() / 3600
                time_bonus = 0
                if hours_before_end >= self.config['time_bonus_hours']:
                    time_bonus = min(self.config['innovation_bonus'] * 0.5, 10)  # Max 10 bonus points
                
                final_points = result['points'] + time_bonus
            else:
                final_points = 0
            
            format_data[str(result['problem_id'])] = {
                'time': dt, 
                'points': result['points'],
                'time_bonus': time_bonus if result['points'] else 0,
                'final_points': final_points
            }
            points += final_points

        participation.cumtime = max(cumtime, 0)
        participation.score = round(points, self.contest.points_precision)
        participation.tiebreaker = 0  # For now, no special tiebreaking
        participation.format_data = format_data
        participation.save()

    def display_user_problem(self, participation, contest_problem):
        format_data = (participation.format_data or {}).get(str(contest_problem.id))
        if format_data:
            points = format_data['final_points']
            time_bonus = format_data.get('time_bonus', 0)
            
            if points:
                time = format_data['time']
                pretty_time = nice_repr(timedelta(seconds=time), 'noday')
                
                bonus_display = ''
                if time_bonus > 0:
                    bonus_display = format_html(' <span class="time-bonus">(+{} early bonus)</span>', 
                                              floatformat(time_bonus, 1))
                
                return format_html(
                    '<td class="user-points"><a href="{0}">{1}{2}<div class="solving-time">{3}</div></a></td>',
                    reverse('contest_user_submissions',
                            args=[self.contest.key, participation.user.user.username, contest_problem.problem.code]),
                    floatformat(points, -self.contest.points_precision),
                    bonus_display,
                    pretty_time,
                )
        return mark_safe('<td class="user-points"></td>')

    def display_participation_result(self, participation):
        return format_html(
            '<td class="user-points">{points}<div class="solving-time">{cumtime}</div></td>',
            points=floatformat(participation.score, -self.contest.points_precision),
            cumtime=nice_repr(timedelta(seconds=participation.cumtime), 'noday') if participation.cumtime else '',
        )

    def get_problem_breakdown(self, participation, contest_problems):
        """Display problem breakdown for hackathon format"""
        format_data = participation.format_data or {}
        problems = []
        
        for contest_problem in contest_problems:
            problem_data = format_data.get(str(contest_problem.id), {})
            if problem_data:
                time_str = nice_repr(timedelta(seconds=problem_data['time']), 'noday')
                points = problem_data.get('final_points', 0)
                time_bonus = problem_data.get('time_bonus', 0)
                
                bonus_str = f' (+{time_bonus:.1f} early)' if time_bonus > 0 else ''
                problems.append(f"{points:.1f}{bonus_str} ({time_str})")
            else:
                problems.append('0')
        
        return problems

    def get_label_for_problem(self, index):
        """Use milestone-style labels for hackathon problems"""
        milestones = ['Ideation', 'Prototype', 'MVP', 'Demo', 'Final']
        if index < len(milestones):
            return milestones[index]
        return f'Phase {index + 1}'

    def get_short_form_display(self):
        return _('Hackathon format with milestone-based scoring and time bonuses (DEV MODE)')