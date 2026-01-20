import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';

export const Results: React.FC = () => {
    const navigate = useNavigate();
    const { state } = useLocation();
    const { sessionId, roomId } = state || {};

    return (
        <div className="container" style={{ textAlign: 'center', marginTop: 50 }}>
            <h1>GD Completed</h1>
            {roomId && <p>Room: {roomId}</p>}
            <div className="card">
                <h2>Performance Summary</h2>
                <p>Thank you for participating!</p>
                <div style={{ margin: '20px 0', padding: 20, background: '#f8f9fa', borderRadius: 8 }}>
                    <h3>Your Participation Score</h3>
                    <p style={{ fontSize: 24, fontWeight: 'bold' }}>Processing...</p>
                    <p>(Analytics integration pending)</p>
                </div>
                <button className="btn" onClick={() => navigate('/')}>Back to Home</button>
            </div>
        </div>
    );
};
