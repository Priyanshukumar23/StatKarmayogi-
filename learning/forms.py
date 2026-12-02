from django import forms
from .models import LearningMaterial
from .models import Subject, Topic


class LearningMaterialForm(forms.ModelForm):

    class Meta:
        model = LearningMaterial
        fields = ['title', 'file']

    def clean_file(self):
        file = self.cleaned_data['file']

        allowed_extensions = ['.pdf', '.docx', '.txt']
        extension = '.' + file.name.split('.')[-1].lower()

        if extension not in allowed_extensions:
            raise forms.ValidationError(
                'Only PDF, DOCX and TXT files are allowed.'
            )

        return file


class SubjectForm(forms.ModelForm):

    class Meta:
        model = Subject
        fields = ['name', 'description', 'syllabus', 'documentation_link', 'video_link']
        widgets = {
            'syllabus': forms.ClearableFileInput(attrs={
                'accept': '.pdf,.docx,.txt',
                'class': 'block w-full text-sm text-slate-600 dark:text-zinc-300 border border-slate-300 dark:border-white/15 rounded-xl cursor-pointer bg-slate-50 dark:bg-white/5 focus:outline-none file:mr-4 file:py-2.5 file:px-4 file:border-0 file:bg-teal-700 dark:file:bg-[#ef233c] file:text-white file:font-semibold hover:file:bg-teal-800 dark:hover:file:bg-red-700'
            }),
            'documentation_link': forms.URLInput(attrs={
                'placeholder': 'https://docs.example.com/course-documentation',
                'class': 'w-full border border-slate-300 dark:border-white/15 rounded-lg px-4 py-2.5 bg-white dark:bg-white/5 text-slate-800 dark:text-white focus:outline-none focus:ring-2 focus:ring-teal-500 dark:focus:ring-[#ef233c]/40 dark:focus:border-[#ef233c]'
            }),
            'video_link': forms.URLInput(attrs={
                'placeholder': 'https://www.youtube.com/watch?v=...',
                'class': 'w-full border border-slate-300 dark:border-white/15 rounded-lg px-4 py-2.5 bg-white dark:bg-white/5 text-slate-800 dark:text-white focus:outline-none focus:ring-2 focus:ring-teal-500 dark:focus:ring-[#ef233c]/40 dark:focus:border-[#ef233c]'
            }),
        }

    def clean_syllabus(self):
        syllabus = self.cleaned_data.get('syllabus')
        if not syllabus:
            return syllabus

        allowed_extensions = ['.pdf', '.docx', '.txt']
        extension = '.' + syllabus.name.split('.')[-1].lower()

        if extension not in allowed_extensions:
            raise forms.ValidationError(
                'Only PDF, DOCX and TXT files are allowed for the syllabus.'
            )

        if syllabus.size > 10 * 1024 * 1024:
            raise forms.ValidationError('Maximum syllabus file size is 10 MB.')

        return syllabus


class TopicForm(forms.ModelForm):

    class Meta:
        model = Topic
        fields = ['subject', 'name', 'description']
