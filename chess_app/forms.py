from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class CustomUserCreationForm(UserCreationForm):
    """Custom user registration form with additional styling"""
    email = forms.EmailField(required=True, help_text='Required. Enter a valid email address.')
    
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
            
        self.fields['username'].widget.attrs['placeholder'] = 'Enter username'
        self.fields['email'].widget.attrs['placeholder'] = 'Enter email address'
        self.fields['password1'].widget.attrs['placeholder'] = 'Enter password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'
        
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class MoveForm(forms.Form):
    """Form for chess move input"""
    move = forms.CharField(
        max_length=5,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., e2e4',
            'pattern': '[a-h][1-8][a-h][1-8][qrbn]?',
            'title': 'Enter move in UCI format (e.g., e2e4, e7e8q for promotion)'
        }),
        help_text='Enter move in UCI format (e.g., e2e4, e7e8q for promotion)'
    )
    
    def clean_move(self):
        move = self.cleaned_data['move'].lower().strip()
        
        if len(move) < 4 or len(move) > 5:
            raise forms.ValidationError("Move designation must be 4 or 5 characters long")
        
        if not (move[0] in 'abcdefgh' and move[1] in '12345678'):
            raise forms.ValidationError("Invalid starting square designation")
            
        if not (move[2] in 'abcdefgh' and move[3] in '12345678'):
            raise forms.ValidationError("Invalid destination square designation")
        
        if len(move) == 5 and move[4] not in 'qrbn':
            raise forms.ValidationError("Invalid promotion piece designation (must be q, r, b, or n)")
        
        return move

