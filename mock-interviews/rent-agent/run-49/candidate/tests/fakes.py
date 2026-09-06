"""Small deterministic test doubles. No network is used by these helpers."""


class ScriptedModel(object):
    """Return scripted ``(raw, usage)`` pairs and record every prompt."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, model_ip, session_id, user_content):
        self.calls.append({
            "model_ip": model_ip,
            "session_id": session_id,
            "user_content": user_content,
        })
        if not self.replies:
            raise AssertionError("mock model received more calls than expected")
        return self.replies.pop(0)

