from django.http import HttpResponse
from django.shortcuts import render
from judge.views import TitledTemplateView


class HackathonTestView(TitledTemplateView):
    """Test view to verify live editing works for hackathon development"""
    template_name = 'hackathon/test.html'
    title = 'Hackathon Test - Live Edit Working!'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['message'] = 'This is a test hackathon view to verify volume mounting!'
        context['features'] = [
            'Team Formation',
            'Project Submission', 
            'Milestone Tracking',
            'Custom Scoring',
            'Time Bonuses'
        ]
        return context


def hackathon_simple_test(request):
    """Simple function-based view for quick testing"""
    return HttpResponse("""
    <h1>🚀 Hackathon Live Edit Test - UPDATED!</h1>
    <p><strong>SUCCESS!</strong> Volume mounting is working perfectly!</p>
    <p>You can now develop the full hackathon system with live editing!</p>
    <ul>
        <li> Volume mounts active</li>
        <li> Views can be edited live - THIS CHANGE HAPPENED INSTANTLY!</li>
        <li> Templates can be edited live</li>
        <li> Models can be added live</li>
        <li> Ready for hackathon development!</li>
    </ul>
    <hr>
    <h2>Next Steps for Hackathon Implementation:</h2>
    <ol>
        <li>Create Team models</li>
        <li>Add project submission system</li>
        <li>Build evaluation interface</li>
        <li>Custom hackathon templates</li>
    </ol>
    """)