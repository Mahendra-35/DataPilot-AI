import pandas as pd

from django.core.management.base import BaseCommand

from apps.datasets.models import Dataset


class Command(BaseCommand):

    help = 'Process previously uploaded datasets'

    def handle(self, *args, **options):

        datasets = Dataset.objects.filter(
            status='uploaded'
        )

        total = datasets.count()

        self.stdout.write(
            self.style.WARNING(
                f'Found {total} uploaded datasets.'
            )
        )

        for dataset in datasets:

            self.stdout.write(
                f'Processing: {dataset.name}'
            )

            try:

                if dataset.file_type == 'csv':

                    df = pd.read_csv(
                        dataset.file.path
                    )

                elif dataset.file_type == 'xlsx':

                    df = pd.read_excel(
                        dataset.file.path
                    )

                else:

                    raise ValueError(
                        'Unsupported file format.'
                    )

                dataset.row_count = len(df)
                dataset.column_count = len(df.columns)
                dataset.status = 'ready'

                dataset.save(
                    update_fields=[
                        'row_count',
                        'column_count',
                        'status'
                    ]
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Success: {dataset.name} '
                        f'({dataset.row_count} rows, '
                        f'{dataset.column_count} columns)'
                    )
                )

            except Exception as e:

                dataset.status = 'failed'
                dataset.row_count = 0
                dataset.column_count = 0

                dataset.save(
                    update_fields=[
                        'row_count',
                        'column_count',
                        'status'
                    ]
                )

                self.stdout.write(
                    self.style.ERROR(
                        f'Failed: {dataset.name} - {str(e)}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                'Dataset processing completed!'
            )
        )