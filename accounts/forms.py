from django.contrib.auth.forms import AuthenticationForm, UserCreationForm


class BootstrapForm:
    """Give every input Bootstrap's form-control look."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class JoinForm(BootstrapForm, UserCreationForm):
    pass


class LoginForm(BootstrapForm, AuthenticationForm):
    pass
