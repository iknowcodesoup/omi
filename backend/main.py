import json
import os

from fastapi import FastAPI
from routers import (
    workflow,
    chat,
    firmware,
    plugins,
    transcribe,
    notifications,
    speech_profile,
    agents,
    users,
    trends,
    sync,
    apps,
    custom_auth,
    payment,
    integration,
    conversations,
    memories,
    mcp,
    mcp_sse,
    oauth,
    auth,
    action_items,
    task_integrations,
    integrations,
    other,
    developer,
    updates,
    calendar_meetings,
    imports,
    knowledge_graph,
    wrapped,
    folders,
    goals,
)

# V2 routers (single-user, no auth)
from routers.v2 import conversations as v2_conversations
from routers.v2 import memories as v2_memories
from routers.v2 import chat as v2_chat
from routers.v2 import settings as v2_settings

from utils.other.timeout import TimeoutMiddleware

# Initialize database for v2 API (single-user mode)
from database.sql_connection import init_database

# Firebase initialization (only for multi-user/legacy mode)
if os.getenv('SINGLE_USER_MODE', 'true').lower() != 'true':
    import firebase_admin
    if os.environ.get('SERVICE_ACCOUNT_JSON'):
        service_account_info = json.loads(os.environ["SERVICE_ACCOUNT_JSON"])
        credentials = firebase_admin.credentials.Certificate(service_account_info)
        firebase_admin.initialize_app(credentials)
    else:
        firebase_admin.initialize_app()

app = FastAPI()

# Initialize database tables for v2 API (single-user mode)
# This creates tables if they don't exist and is safe to call multiple times
init_database()

app.include_router(transcribe.router)
app.include_router(conversations.router)
app.include_router(action_items.router)
app.include_router(task_integrations.router)
app.include_router(integrations.router)
app.include_router(memories.router)
app.include_router(chat.router)
app.include_router(plugins.router)
app.include_router(speech_profile.router)
# app.include_router(screenpipe.router)
app.include_router(notifications.router)
app.include_router(workflow.router)
app.include_router(integration.router)
app.include_router(agents.router)
app.include_router(users.router)
app.include_router(trends.router)

app.include_router(other.router)

app.include_router(firmware.router)
app.include_router(updates.router)
app.include_router(sync.router)

app.include_router(apps.router)
app.include_router(custom_auth.router)
app.include_router(calendar_meetings.router)
app.include_router(oauth.router)  # Added oauth router (for Omi Apps)
app.include_router(auth.router)  # Added auth router (for the main Omi App, this is the core auth router)


app.include_router(payment.router)
app.include_router(mcp.router)
app.include_router(mcp_sse.router)
app.include_router(developer.router)
app.include_router(imports.router)
app.include_router(wrapped.router)
app.include_router(folders.router)
app.include_router(knowledge_graph.router)
app.include_router(goals.router)

# V2 API (single-user, no auth)
app.include_router(v2_conversations.router)
app.include_router(v2_memories.router)
app.include_router(v2_chat.router)
app.include_router(v2_settings.router)


methods_timeout = {
    "GET": os.environ.get('HTTP_GET_TIMEOUT'),
    "PUT": os.environ.get('HTTP_PUT_TIMEOUT'),
    "PATCH": os.environ.get('HTTP_PATCH_TIMEOUT'),
    "DELETE": os.environ.get('HTTP_DELETE_TIMEOUT'),
}

app.add_middleware(TimeoutMiddleware, methods_timeout=methods_timeout)

# Modal deployment configuration (only for cloud deployment, not needed for single-user local mode)
try:
    from modal import Image, App, asgi_app, Secret

    modal_app = App(
        name='backend',
        secrets=[Secret.from_name("gcp-credentials"), Secret.from_name('envs')],
    )
    image = Image.debian_slim().apt_install('ffmpeg', 'git', 'unzip').pip_install_from_requirements('requirements.txt')

    @modal_app.function(
        image=image,
        keep_warm=0,
        memory=(512, 1024),
        cpu=2,
        allow_concurrent_inputs=10,
        timeout=60 * 10,
    )
    @asgi_app()
    def api():
        return app
except ImportError:
    # Modal not installed - running in local mode
    pass


paths = ['_temp', '_samples', '_segments', '_speech_profiles']
for path in paths:
    if not os.path.exists(path):
        os.makedirs(path)
