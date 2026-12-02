from django.test import TestCase
from api.serializers.task_create_serializer import TaskCreateSerializer

class SerializerTestCase(TestCase):
    def setUp(self):
        self.valid_data = {'model': 'test-model',
            'start_at': '2026-12-03T10:00:00','end_at': '2026-12-03T12:00:00',
            'timezone': 'Europe/Moscow'}

    def test_valid_task_data(self):
        serializer = TaskCreateSerializer(data=self.valid_data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data['model'], 'test-model')
        self.assertEqual(serializer.validated_data['timezone'], 'Europe/Moscow')

    def test_model_is_required(self):
        data = self.valid_data.copy()
        data.pop('model')
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('model', serializer.errors)

    def test_start_at_is_required(self):
        data = self.valid_data.copy()
        data.pop('start_at')
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('start_at', serializer.errors)

    def test_end_at_is_required(self):
        data = self.valid_data.copy()
        data.pop('end_at')
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('end_at', serializer.errors)

    def test_timezone_is_required(self):
        data = self.valid_data.copy()
        data.pop('timezone')
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('timezone', serializer.errors)

    def test_invalid_datetime_format(self):
        data = self.valid_data.copy()
        data['start_at'] = 'not-datetime'
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('start_at', serializer.errors)

    def test_invalid_model_type(self):
        data = self.valid_data.copy()
        data['model'] = ['test-model']
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('model', serializer.errors)

    def test_invalid_timezone(self):
        data = self.valid_data.copy()
        data['timezone'] = 'Invalid/Timezone'
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('timezone', serializer.errors)

    def test_invalid_date_range(self):
        data = self.valid_data.copy()
        data['start_at'] = '2026-12-03T12:00:00'
        data['end_at'] = '2026-12-03T10:00:00'
        serializer = TaskCreateSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertTrue('non_field_errors' in serializer.errors or 'end_at' in serializer.errors)
