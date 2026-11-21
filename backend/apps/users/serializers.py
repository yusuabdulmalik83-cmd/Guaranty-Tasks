from rest_framework import serializers

from .models import User


class MeSerializer(serializers.ModelSerializer):
    """`admin_role` is included so the frontend can decide whether to show
    the admin navigation/shell at all — it was excluded in Phase 2 because
    no endpoint should let a user *set* their own role, not because
    knowing your own role is sensitive. This field stays in
    `read_only_fields` below, same as everything else here: nothing on
    `/me/` has ever been writable, and this doesn't change that. Actual
    authorization is still enforced entirely server-side by Phase 8's RBAC
    permission classes — this field only affects what the UI chooses to
    render, never what a request is allowed to do.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "is_email_verified",
            "status",
            "admin_role",
            "referral_code",
            "date_joined",
        ]
        read_only_fields = fields
