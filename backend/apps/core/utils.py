from django.db import transaction


def next_number(model, field, prefix, width=5):
    """PREFIX-00001 style running numbers, e.g. next_number(Voucher, 'voucher_no', 'CP')."""
    with transaction.atomic():
        last = (
            model.objects.select_for_update()
            .filter(**{f"{field}__startswith": f"{prefix}-"})
            .order_by(f"-{field}")
            .values_list(field, flat=True)
            .first()
        )
        n = 1
        if last:
            try:
                n = int(last.rsplit("-", 1)[1]) + 1
            except (IndexError, ValueError):
                n = model.objects.count() + 1
        return f"{prefix}-{n:0{width}d}"
