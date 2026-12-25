def requires_role(role_or_group):
    roles = [role_or_group] if isinstance(role_or_group, str) else list(role_or_group)

    def deco(fn):
        fn.__roles__ = roles
        return fn
    return deco
