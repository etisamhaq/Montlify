from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from agents.models import AgentWorkflowTemplate, AgentWorkflowRun, AgentWorkflowApproval
from agents.services.workflow_engine import WorkflowEngine


class AgentsApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='agents@example.com', password='Passw0rd!')
        self.client.force_authenticate(self.user)
        WorkflowEngine.ensure_default_templates(self.user)

    def test_list_templates(self):
        url = reverse('agents:template-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    @patch('agents.views.execute_agent_workflow_run.delay')
    def test_create_run(self, mocked_delay):
        url = reverse('agents:run-list-create')
        payload = {
            'template_slug': 'seo-execution-agent',
            'input_payload_json': {
                'prompt': 'Create an SEO strategy for a B2B SaaS analytics product.'
            }
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('id', response.data)
        mocked_delay.assert_called_once()

    def test_memory_crud(self):
        create_url = reverse('agents:memory-list-create')
        payload = {
            'owner_type': 'user',
            'owner_id': str(self.user.id),
            'memory_type': 'brand_voice',
            'key': 'tone',
            'value_json': {'style': 'professional', 'constraints': ['no hype']},
            'is_active': True,
        }
        create_resp = self.client.post(create_url, payload, format='json')
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)

        memory_id = create_resp.data['id']
        detail_url = reverse('agents:memory-detail', kwargs={'id': memory_id})
        patch_resp = self.client.patch(detail_url, {'value_json': {'style': 'friendly'}}, format='json')
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data['value_json']['style'], 'friendly')

    @patch('agents.services.workflow_engine.WorkflowEngine.execute')
    def test_approval_approve_resumes_run(self, mocked_execute):
        mocked_execute.return_value = {'outputs': {}, 'errors': []}

        template = AgentWorkflowTemplate.objects.get(slug='seo-execution-agent')
        run = AgentWorkflowRun.objects.create(
            template=template,
            created_by=self.user,
            status='waiting_approval',
            input_payload_json={'prompt': 'x'},
        )
        step = run.step_runs.create(
            step_key='approve_plan',
            step_type='approval',
            status='awaiting_approval',
        )
        approval = AgentWorkflowApproval.objects.create(
            run=run,
            step_run=step,
            requested_by=self.user,
            status='pending',
        )

        with patch('agents.views.resume_agent_workflow_after_approval.delay') as delay_mock:
            url = reverse('agents:approval-approve', kwargs={'approval_id': approval.id})
            response = self.client.post(url, {'review_notes': 'Looks good'}, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            delay_mock.assert_called_once()
