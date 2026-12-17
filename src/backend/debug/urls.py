"""Debug Urls to check the layout of emails"""

from django.urls import path

from debug.views import (
    DebugViewMaildomainInvitationHtml,
    DebugViewMaildomainInvitationTxt,
    DebugViewNewMailboxHtml,
)

urlpatterns = [
    path(
        "__debug__/mail/new_mailbox_html",
        DebugViewNewMailboxHtml.as_view(),
        name="debug.mail.new_mailbox_html",
    ),
    path(
        "__debug__/mail/maildomain_invitation_txt",
        DebugViewMaildomainInvitationTxt.as_view(),
        name="debug.mail.maildomain_invitation_txt",
    ),
    path(
        "__debug__/mail/maildomain_invitation_html",
        DebugViewMaildomainInvitationHtml.as_view(),
        name="debug.mail.maildomain_invitation_html",
    ),
]
