import axios from 'axios';

const api = axios.create({
    baseURL: '/api' // Uses proxy in Vite config to point to backend
});

export const apiService = {
    createSession: (topic: string) => api.post('/session/create', { topic }),
    joinLobby: (participantId: string, peerId: string, name: string) =>
        api.post('/session/join-lobby', { participantId, peerId, name }),
    getSessionStatus: (sessionId: string) => api.get(`/session/status?sessionId=${sessionId}`),
    // startSession: (sessionId: string) => api.post(`/session/start?sessionId=${sessionId}`), // Deprecated by auto-start
    getMyRoom: (sessionId: string, participantId: string) =>
        api.get(`/session/my-room?sessionId=${sessionId}&participantId=${participantId}`),
    sendTranscript: (sessionId: string, roomId: string | undefined, speakerId: string, text: string) =>
        api.post('/transcript/add', { sessionId, roomId, speakerId, text }),
    getTranscripts: (sessionId: string, roomId?: string) =>
        api.get(`/transcript/${sessionId}${roomId ? `?roomId=${roomId}` : ''}`),
    api: api // Expose instance
};
