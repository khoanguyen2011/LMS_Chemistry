from django import template
from django.db.models import Avg

register = template.Library()

@register.filter
def exam_avg_score(exam):
    result = exam.attempts.filter(
        status__in=['submitted', 'auto_submitted'],
        score__isnull=False
    ).aggregate(avg=Avg('score'))
    val = result['avg']
    return round(val, 1) if val is not None else None

@register.filter
def exam_pass_rate(exam):
    attempts = exam.attempts.filter(
        status__in=['submitted', 'auto_submitted'],
        score__isnull=False
    )
    total = attempts.count()
    if not total:
        return None
    passed = attempts.filter(score__gte=exam.passing_score).count()
    return round(passed / total * 100, 1)

@register.filter
def dict_key(d, key):
    """Get dict value by key in template."""
    return d.get(key)
