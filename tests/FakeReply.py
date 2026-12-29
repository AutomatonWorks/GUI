class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))
