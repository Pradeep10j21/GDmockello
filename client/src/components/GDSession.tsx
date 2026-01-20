import React, { useEffect, useState, useRef } from 'react';
import { useParams, useLocation, useNavigate } from 'react-router-dom';
import { usePeer } from '../context/PeerContext';
import { apiService } from '../services/api';

interface Participant {
    peerId: string;
    isAi: boolean;
    stream?: MediaStream;
}

export const GDSession: React.FC = () => {
    const { sessionId, roomId } = useParams();
    const { state } = useLocation(); // { name, myPeerId }
    const navigate = useNavigate();
    const { peer, myPeerId } = usePeer();
    const [participants, setParticipants] = useState<Participant[]>([]);
    const [myStream, setMyStream] = useState<MediaStream | null>(null);
    const [transcripts, setTranscripts] = useState<any[]>([]);
    const [timeLeft, setTimeLeft] = useState(600); // 10 mins

    const processedTranscriptIds = useRef<Set<string>>(new Set());
    const peersRef = useRef<{ [key: string]: any }>({}); // Store calls

    // 1. Get User Media
    useEffect(() => {
        navigator.mediaDevices.getUserMedia({ video: true, audio: true })
            .then(stream => {
                setMyStream(stream);
                // self video
            })
            .catch(err => console.error("Media error", err));
    }, []);

    // 2. Fetch Room & Connect Peers
    useEffect(() => {
        if (!sessionId || !myPeerId || !myStream || !peer) return;

        const initRoom = async () => {
            try {
                const res = await apiService.getMyRoom(sessionId, myPeerId);
                const roomPeers: string[] = res.data.participants || [];

                // Identify AI vs Humans
                const initialParticipantsList = roomPeers.map(pid => ({
                    peerId: pid,
                    isAi: pid.startsWith('ai-')
                }));
                // Filter out self
                const others = initialParticipantsList.filter(p => p.peerId !== myPeerId);

                setParticipants(prev => {
                    // Update participants but keep existing streams if any
                    // For simplicity, just reset or merge
                    return others; // Simplified
                });

                // Connect to humans
                others.forEach(p => {
                    if (!p.isAi && !peersRef.current[p.peerId]) {
                        console.log("Calling peer", p.peerId);
                        const call = peer.call(p.peerId, myStream);

                        call.on('stream', remoteStream => {
                            console.log("Received stream from", p.peerId);
                            addStreamToParticipant(p.peerId, remoteStream);
                        });

                        peersRef.current[p.peerId] = call;
                    }
                });
            } catch (e) {
                console.error(e);
            }
        };

        initRoom();

        // Listen for incoming calls
        peer.on('call', call => {
            console.log("Incoming call from", call.peer);
            call.answer(myStream);
            call.on('stream', remoteStream => {
                addStreamToParticipant(call.peer, remoteStream);
            });
        });

    }, [sessionId, myPeerId, myStream, peer]);

    const addStreamToParticipant = (pid: string, stream: MediaStream) => {
        setParticipants(prev => prev.map(p => {
            if (p.peerId === pid) return { ...p, stream };
            return p;
        }));
    };

    const [isTalking, setIsTalking] = useState(false);
    const recognitionRef = useRef<any>(null);

    // 3. Transcription & AI Speech
    useEffect(() => {
        // Speech Recognition Setup
        const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
        if (SpeechRecognition) {
            const recognition = new SpeechRecognition();
            recognition.continuous = false; // Manual control
            recognition.interimResults = false;
            recognition.lang = 'en-US';

            recognition.onresult = (event: any) => {
                const last = event.results.length - 1;
                const text = event.results[last][0].transcript;
                console.log("Recognized:", text);
                apiService.sendTranscript(sessionId!, roomId, myPeerId, text);
            };

            recognitionRef.current = recognition;
        }
    }, [sessionId, roomId, myPeerId]);

    const startTalking = () => {
        setIsTalking(true);
        // Barge-in: Stop AI immediately
        window.speechSynthesis.cancel();

        if (recognitionRef.current) {
            try {
                recognitionRef.current.start();
            } catch (e) { console.error("Recog start error", e) }
        }
    };

    const stopTalking = () => {
        setIsTalking(false);
        if (recognitionRef.current) {
            recognitionRef.current.stop();
        }
    };

    const speakNaturally = (text: string) => {
        // Simple logic to slow down and break sentences
        // Split by punctuation for natural pauses if needed, 
        // but SpeechSynthesisUtterance usually handles it if rate is slow.
        const utt = new SpeechSynthesisUtterance(text);
        utt.rate = 0.9; // Slightly slower
        // utt.pitch = 1.0; 
        window.speechSynthesis.speak(utt);
    };

    // 4. Poll Transcripts (to hear AI)
    useEffect(() => {
        const interval = setInterval(async () => {
            if (!sessionId) return;
            try {
                // Poll for session status / room logic?
                // For transcripts, we fetch by sessionId AND roomId
                const tRes = await apiService.getTranscripts(sessionId, roomId);
                const newTranscripts = tRes.data;
                setTranscripts(newTranscripts);

                // Check for new AI speech
                newTranscripts.forEach((t: any) => {
                    const pid = t.speakerId;
                    if (pid.startsWith('ai-') && !processedTranscriptIds.current.has(t._id)) {
                        // Speak it
                        speakNaturally(t.text);
                        processedTranscriptIds.current.add(t._id);
                    }
                });
            } catch (e) {
                console.error(e);
            }
        }, 3000);
        return () => clearInterval(interval);
    }, [sessionId]);

    // 5. Timer
    useEffect(() => {
        const interval = setInterval(() => {
            setTimeLeft(prev => {
                if (prev <= 1) {
                    clearInterval(interval);
                    navigate('/results', { state: { sessionId, roomId } });
                    return 0;
                }
                return prev - 1;
            });
        }, 1000);
        return () => clearInterval(interval);
    }, [navigate]);

    return (
        <div className="container">
            <h2>GD Session: {sessionId} (Room: {roomId})</h2>
            <div>Time Left: {Math.floor(timeLeft / 60)}:{(timeLeft % 60).toString().padStart(2, '0')}</div>

            <div className="video-grid">
                {/* My Video */}
                <div className="video-container">
                    {myStream && <video ref={ref => { if (ref) ref.srcObject = myStream }} autoPlay muted playsInline />}
                    <div className="name-tag">You</div>
                </div>

                {participants.map(p => (
                    <div key={p.peerId} className="video-container">
                        {p.isAi ? (
                            <div style={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#333', color: 'white' }}>
                                🤖 AI Candidate
                            </div>
                        ) : (
                            p.stream ?
                                <video ref={ref => { if (ref) ref.srcObject = (p.stream as MediaStream) }} autoPlay playsInline />
                                : <div style={{ color: 'white', padding: 20 }}>Connecting...</div>
                        )}
                        <div className="name-tag">{p.isAi ? "AI Agent" : `Peer ${p.peerId.substr(0, 4)}`}</div>
                    </div>
                ))}
            </div>

            <div className="card" style={{ marginTop: 20, maxHeight: 200, overflowY: 'auto' }}>
                <h3>Transcript</h3>
                {transcripts.map((t, i) => (
                    <div key={i}>
                        <strong>{t.speakerId.startsWith('ai-') ? 'AI' : t.speakerId.substr(0, 4)}:</strong> {t.text}
                    </div>
                ))}
            </div>
            {/* Mic Control Bar */}
            <div style={{
                position: 'fixed', bottom: 20, left: '50%', transform: 'translateX(-50%)',
                background: '#2c3e50', padding: '15px 30px', borderRadius: '50px',
                boxShadow: '0 4px 15px rgba(0,0,0,0.3)', zIndex: 1000
            }}>
                <button
                    onMouseDown={startTalking}
                    onMouseUp={stopTalking}
                    onTouchStart={startTalking}
                    onTouchEnd={stopTalking}
                    style={{
                        width: '80px', height: '80px', borderRadius: '50%', border: 'none',
                        background: isTalking ? '#e74c3c' : '#3498db',
                        color: 'white', fontSize: '14px', fontWeight: 'bold', cursor: 'pointer',
                        boxShadow: isTalking ? '0 0 15px #e74c3c' : 'none',
                        transition: 'all 0.2s',
                        userSelect: 'none',
                        WebkitUserSelect: 'none'
                    }}
                >
                    {isTalking ? "LISTENING" : "HOLD TO TALK"}
                </button>
            </div>
        </div>
    );
};
