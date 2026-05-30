import json
from channels.generic.websocket import AsyncWebsocketConsumer


class LeaderboardConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add('leaderboard', self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard('leaderboard', self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        await self.channel_layer.group_send('leaderboard', {
            'type': 'score.update',
            'player': data.get('player', ''),
            'score': data.get('score', 0),
            'category': data.get('category', 'All'),
        })

    async def score_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'score_update',
            'player': event['player'],
            'score': event['score'],
            'category': event['category'],
        }))
