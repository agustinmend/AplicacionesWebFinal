def user_to_dict(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
    }


def profile_to_dict(user, payload, roles_claim):
    profile = user_to_dict(user)
    profile["roles"] = payload.get(roles_claim, [])
    profile["permissions"] = payload.get("permissions", [])
    return profile


def health_to_dict(service):
    return {"status": "ok", "service": service, "database": "ok"}


def error_to_dict(code, message, fields=None):
    result = {"error": {"code": code, "message": message}}
    if fields:
        result["error"]["fields"] = fields
    return result


def auth_error_to_dict(error):
    return error_to_dict(error.error["code"], error.error["description"])
