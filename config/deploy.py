STATIC_BACKENDS = {
    True: "django.contrib.staticfiles.storage.StaticFilesStorage",
    False: "whitenoise.storage.CompressedManifestStaticFilesStorage",
}


def env_flag(env, name):
    return env.get(name, "False") == "True"


def split_list(value):
    return [item.strip() for item in value.split(",") if item.strip()]


def allowed_hosts(env):
    hosts = split_list(env.get("ALLOWED_HOSTS", "localhost,127.0.0.1"))
    render_host = env.get("RENDER_EXTERNAL_HOSTNAME")
    if render_host and render_host not in hosts:
        hosts.append(render_host)
    return hosts


def trusted_origins(env):
    origins = split_list(env.get("CSRF_TRUSTED_ORIGINS", ""))
    render_host = env.get("RENDER_EXTERNAL_HOSTNAME")
    if render_host:
        origins.append(f"https://{render_host}")
    return origins


def https_settings(env):
    if not env_flag(env, "HTTPS_ONLY"):
        return {}
    return {
        "SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https"),
        "SECURE_SSL_REDIRECT": True,
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_HSTS_SECONDS": int(env.get("SECURE_HSTS_SECONDS", "3600")),
        "SECURE_HSTS_INCLUDE_SUBDOMAINS": True,
    }


def static_backend(debug):
    return STATIC_BACKENDS[debug]
