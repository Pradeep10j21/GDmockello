import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { PeerProvider } from './context/PeerContext';
import { WaitingRoom } from './components/WaitingRoom';
import { GDSession } from './components/GDSession';
import { Results } from './components/Results';

function App() {
    return (
        <PeerProvider>
            <Router>
                <Routes>
                    <Route path="/" element={<WaitingRoom />} />
                    <Route path="/session/:sessionId/room/:roomId" element={<GDSession />} />
                    <Route path="/results" element={<Results />} />
                </Routes>
            </Router>
        </PeerProvider>
    );
}

export default App;
