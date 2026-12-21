"""Prepare a selector migration in memory. Never read or change a controller."""
import re
from cat_pools import MANUAL_EXIT, MANUAL_FIRST


def selection_plan(previous, current):
    """Translate a previously read Mihomo selector snapshot against new /proxies.

    Only match a declared new selector and a unique, still available choice.
    A raw airport exit is distinct from a group with the same display name.
    Return unresolved selectors for review instead of guessing a substitute.
    """
    plan, unresolved = {}, set()
    for source, record in previous.items():
        if record.get('type') != 'Selector' or source == 'GLOBAL':
            continue
        group = re.sub(r'^jimmy\s*·\s*', '', source, flags=re.I)
        target = current.get(group, {})
        choice = record.get('now', '')
        if choice in previous and previous[choice].get('type') in ('Selector', 'URLTest', 'Fallback'):
            choice = re.sub(r'^jimmy\s*·\s*', '', choice, flags=re.I)
        choices = target.get('all', [])
        if (group == '手动节点' and choice == MANUAL_EXIT and choice not in choices
                and current.get(MANUAL_FIRST, {}).get('all') == [MANUAL_EXIT]):
            choice = MANUAL_FIRST
        if (not choice or target.get('type') != 'Selector' or choices.count(choice) != 1
                or group in plan or group in unresolved):
            plan.pop(group, None)
            unresolved.add(group)
            continue
        plan[group] = choice
    return plan, unresolved
