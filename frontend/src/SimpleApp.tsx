import { useState, useEffect, useRef } from 'react';
import axios from 'axios';

const API_URL = 'http://localhost:8000';

interface TeamMember {
  email: string;
  name: string;
  role: string;
  color: string;
}

interface Message {
  id: string;
  type: 'user' | 'ai';
  content: string;
  timestamp: Date;
  member?: TeamMember;
}

function SimpleApp() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [currentMember, setCurrentMember] = useState<TeamMember | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadTeamMembers();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadTeamMembers = async () => {
    try {
      const response = await axios.get(`${API_URL}/`);
      console.log('Team members loaded:', response.data);
      setTeamMembers(response.data.team_members);
      if (response.data.team_members.length > 0) {
        setCurrentMember(response.data.team_members[0]);
        console.log('Current member set to:', response.data.team_members[0]);
      }
    } catch (error) {
      console.error('Failed to load team members:', error);
      // Fallback to hardcoded members if API fails
      const fallbackMembers = [
        { email: 'anike@prohunt.ai', name: 'Anike', role: 'founder', color: '🔵' },
        { email: 'teammate1@prohunt.ai', name: 'Teammate 1', role: 'developer', color: '🟢' },
        { email: 'teammate2@prohunt.ai', name: 'Teammate 2', role: 'product', color: '🟡' }
      ];
      setTeamMembers(fallbackMembers);
      setCurrentMember(fallbackMembers[0]);
    }
  };

  const sendMessage = async () => {
    if (!input.trim() || !currentMember) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: input,
      timestamp: new Date(),
      member: currentMember,
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    try {
      const response = await axios.post(`${API_URL}/chat`, {
        identifier: currentMember.email,
        message: userMessage.content,
      });

      const aiMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'ai',
        content: response.data.response,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      console.error('Failed to send message:', error);
    } finally {
      setIsTyping(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      sendMessage();
    }
  };

  return (
    <div style={{
      height: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#1a1a1a',
      color: '#ffffff',
      fontFamily: 'Arial, sans-serif'
    }}>
      {/* Header */}
      <div style={{
        padding: '1rem',
        borderBottom: '1px solid #333',
        backgroundColor: '#0f0f0f'
      }}>
        <h1 style={{ margin: 0, fontSize: '1.5rem' }}>ProHunt AI Brain</h1>
        <div style={{ marginTop: '0.5rem' }}>
          <label>Current User: </label>
          {teamMembers.length > 0 ? (
            <select
              value={currentMember?.email || ''}
              onChange={(e) => {
                const member = teamMembers.find(m => m.email === e.target.value);
                if (member) {
                  setCurrentMember(member);
                  console.log('Switched to:', member);
                }
              }}
              style={{
                padding: '0.25rem',
                backgroundColor: '#2a2a2a',
                color: '#fff',
                border: '1px solid #444',
                borderRadius: '4px',
                marginLeft: '0.5rem'
              }}
            >
              {teamMembers.map(member => (
                <option key={member.email} value={member.email}>
                  {member.color} {member.name} ({member.role})
                </option>
              ))}
            </select>
          ) : (
            <span style={{ marginLeft: '0.5rem', color: '#888' }}>Loading team members...</span>
          )}
        </div>
      </div>

      {/* Messages Area */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        padding: '1rem',
        backgroundColor: '#0a0a0a'
      }}>
        {messages.length === 0 ? (
          <div style={{ textAlign: 'center', color: '#888', marginTop: '2rem' }}>
            <h2>Welcome to ProHunt AI</h2>
            {!currentMember ? (
              <div>
                <p>Loading team members...</p>
                <button
                  onClick={() => {
                    // Force initialize with Anike
                    const anike = { email: 'anike@prohunt.ai', name: 'Anike', role: 'founder', color: '🔵' };
                    setCurrentMember(anike);
                    setTeamMembers([
                      anike,
                      { email: 'teammate1@prohunt.ai', name: 'Teammate 1', role: 'developer', color: '🟢' },
                      { email: 'teammate2@prohunt.ai', name: 'Teammate 2', role: 'product', color: '🟡' }
                    ]);
                  }}
                  style={{
                    marginTop: '1rem',
                    padding: '0.5rem 1rem',
                    backgroundColor: '#9333ea',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '4px',
                    cursor: 'pointer'
                  }}
                >
                  Click here to initialize
                </button>
              </div>
            ) : (
              <p>You're logged in as {currentMember.color} {currentMember.name}. Start chatting!</p>
            )}
          </div>
        ) : (
          messages.map(message => (
            <div key={message.id} style={{
              marginBottom: '1rem',
              display: 'flex',
              justifyContent: message.type === 'user' ? 'flex-end' : 'flex-start'
            }}>
              <div style={{
                maxWidth: '70%',
                padding: '0.75rem',
                borderRadius: '8px',
                backgroundColor: message.type === 'user' ? '#2a2a2a' : '#1a1a1a',
                border: '1px solid #333'
              }}>
                {message.type === 'user' && message.member && (
                  <div style={{ fontSize: '0.8rem', color: '#888', marginBottom: '0.25rem' }}>
                    {message.member.color} {message.member.name}
                  </div>
                )}
                {message.type === 'ai' && (
                  <div style={{ fontSize: '0.8rem', color: '#9333ea', marginBottom: '0.25rem' }}>
                    🤖 AI Assistant
                  </div>
                )}
                <div style={{ whiteSpace: 'pre-wrap' }}>{message.content}</div>
              </div>
            </div>
          ))
        )}
        {isTyping && (
          <div style={{ color: '#888', fontStyle: 'italic' }}>
            AI is typing...
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div style={{
        padding: '1rem',
        borderTop: '1px solid #333',
        backgroundColor: '#0f0f0f'
      }}>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder={currentMember ? "Type your message..." : "Select a team member first"}
            disabled={!currentMember}
            style={{
              flex: 1,
              padding: '0.75rem',
              backgroundColor: '#1a1a1a',
              color: '#fff',
              border: '1px solid #333',
              borderRadius: '4px',
              fontSize: '1rem'
            }}
          />
          <button
            onClick={sendMessage}
            disabled={!currentMember || !input.trim()}
            style={{
              padding: '0.75rem 1.5rem',
              backgroundColor: currentMember && input.trim() ? '#9333ea' : '#333',
              color: '#fff',
              border: 'none',
              borderRadius: '4px',
              cursor: currentMember && input.trim() ? 'pointer' : 'not-allowed',
              fontSize: '1rem'
            }}
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}

export default SimpleApp;