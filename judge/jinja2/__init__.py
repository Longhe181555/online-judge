import itertools
import json
from urllib.parse import quote

from jinja2.ext import Extension
from mptt.utils import get_cached_trees
from statici18n.templatetags.statici18n import inlinei18n as _inlinei18n


def inlinei18n(*args, **kwargs):
    """Safe wrapper around statici18n.inlinei18n.

    The original function opens pre-generated static files under STATIC_ROOT
    (e.g. 'jsi18n/en/djangojs.js'). In some container setups those files
    may not be present yet, which raises FileNotFoundError and crashes
    template rendering. Return an empty string when the file is missing so
    pages continue to render; encourage generating the static translation
    files with the appropriate management commands in build/deploy.
    """
    try:
        return _inlinei18n(*args, **kwargs)
    except FileNotFoundError:
        # Missing static translation files — fall back to empty JS.
        return ''

from judge.highlight_code import highlight_code
from judge.user_translations import gettext
from . import (camo, datetime, filesize, format, gravatar, language, markdown, rating, reference, render, social,
               spaceless, submission, timedelta)
from . import registry

registry.function('str', str)
registry.filter('str', str)
registry.filter('json', json.dumps)
registry.filter('highlight', highlight_code)
registry.filter('urlquote', quote)
registry.filter('roundfloat', round)
registry.function('inlinei18n', inlinei18n)
registry.function('mptt_tree', get_cached_trees)
registry.function('user_trans', gettext)


@registry.function
def counter(start=1):
    return itertools.count(start).__next__


class DMOJExtension(Extension):
    def __init__(self, env):
        super(DMOJExtension, self).__init__(env)
        env.globals.update(registry.globals)
        env.filters.update(registry.filters)
        env.tests.update(registry.tests)
