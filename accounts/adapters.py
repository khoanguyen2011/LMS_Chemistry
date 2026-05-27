from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter

class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        extra_data = sociallogin.account.extra_data
        user.avatar_url = extra_data.get('picture', '')
        user.google_id = extra_data.get('sub', '')
        if extra_data.get('given_name'):
            user.first_name = extra_data.get('given_name', '')
        if extra_data.get('family_name'):
            user.last_name = extra_data.get('family_name', '')
        user.save()
        return user
