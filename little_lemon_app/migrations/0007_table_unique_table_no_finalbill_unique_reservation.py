from django.db import migrations, models


def remove_duplicate_bills(apps, schema_editor):
    FinalBill = apps.get_model("little_lemon_app", "FinalBill")

    duplicate_user_ids = (
        FinalBill.objects.values("user_id")
        .annotate(row_count=models.Count("id"))
        .filter(row_count__gt=1)
        .values_list("user_id", flat=True)
    )

    for user_id in duplicate_user_ids:
        bill_ids = list(
            FinalBill.objects.filter(user_id=user_id)
            .order_by("bill_at", "id")
            .values_list("id", flat=True)
        )
        FinalBill.objects.filter(id__in=bill_ids[1:]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("little_lemon_app", "0006_reservationtable_billing_reservationtable_total_bill"),
    ]

    operations = [
        migrations.RunPython(remove_duplicate_bills, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="table",
            name="table_no",
            field=models.SmallIntegerField(unique=True),
        ),
        migrations.AddConstraint(
            model_name="finalbill",
            constraint=models.UniqueConstraint(
                fields=("user",),
                name="unique_final_bill_per_reservation",
            ),
        ),
    ]
