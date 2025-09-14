import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Send, Sparkles, Menu, ChevronDown, Plus,
  User, Bot, Copy, ThumbsUp, ThumbsDown,
  RotateCw, Settings, Moon, Sun, Check,
  Zap, MessageSquare, ArrowUpRight
} from 'lucide-react';
import axios from 'axios';
import toast, { Toaster } from 'react-hot-toast';
import ReactMarkdown from 'react-markdown';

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

function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [currentMember, setCurrentMember] = useState<TeamMember | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [showMemberDropdown, setShowMemberDropdown] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    loadTeamMembers();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadTeamMembers = async () => {
    try {
      const response = await axios.get(`${API_URL}/`);
      setTeamMembers(response.data.team_members);
      // Auto-select first member
      if (response.data.team_members.length > 0) {
        setCurrentMember(response.data.team_members[0]);
      }
    } catch (error) {
      toast.error('Failed to load team members');
    }
  };

  const selectMember = (member: TeamMember) => {
    setCurrentMember(member);
    setShowMemberDropdown(false);
    toast.success(`Switched to ${member.name}`, {
      style: {
        background: '#1a1a1a',
        color: '#fff',
        border: '1px solid #333',
      },
      icon: '✨',
    });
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

    // Reset textarea height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }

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
      toast.error('Failed to send message');
    } finally {
      setIsTyping(false);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    // Auto-resize textarea
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 200)}px`;
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const copyMessage = (content: string) => {
    navigator.clipboard.writeText(content);
    toast.success('Copied to clipboard', {
      style: {
        background: '#1a1a1a',
        color: '#fff',
        border: '1px solid #333',
      },
      icon: '📋',
    });
  };

  return (
    <div className="h-screen w-full bg-gradient-to-br from-[#0a0a0a] via-[#0f0f0f] to-[#0a0a0a] flex overflow-hidden relative">
      {/* Background gradient effects */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-purple-600/10 rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '2s' }} />
      </div>

      <Toaster position="top-center" toastOptions={{
        style: {
          background: 'linear-gradient(135deg, rgba(20, 20, 20, 0.95), rgba(30, 30, 30, 0.95))',
          color: '#fff',
          border: '1px solid rgba(147, 51, 234, 0.2)',
          backdropFilter: 'blur(10px)',
        },
      }} />

      {/* Sidebar - Hidden on mobile, toggleable on desktop */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 260, opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="glass border-r border-white/5 flex flex-col overflow-hidden"
          >
            <div className="p-4 border-b border-[#2a2a2a]">
              <button className="w-full px-4 py-3 btn-premium rounded-xl flex items-center justify-center gap-2 text-white transition-all group">
                <Plus className="w-4 h-4 group-hover:rotate-90 transition-transform" />
                <span className="text-sm font-medium">New chat</span>
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4">
              <div className="space-y-2">
                <div className="text-xs text-gray-500 font-medium px-2 mb-2">Today</div>
                {[1, 2, 3].map(i => (
                  <button
                    key={i}
                    className="w-full px-3 py-2 text-left text-sm text-gray-300 hover:bg-white/5 rounded-lg transition-all truncate group"
                  >
                    <MessageSquare className="w-4 h-4 inline mr-2 group-hover:text-purple-400 transition-colors" />
                    Chat session {i}
                  </button>
                ))}
              </div>
            </div>

            <div className="p-4 border-t border-[#2a2a2a] space-y-2">
              <button className="w-full px-3 py-2 text-left text-sm text-gray-300 hover:bg-white/5 rounded-lg transition-all flex items-center gap-2 group">
                <Settings className="w-4 h-4 group-hover:rotate-90 transition-transform" />
                Settings
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="glass-subtle border-b border-white/5 px-4 py-3 flex items-center justify-between z-10">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-2 hover:bg-white/5 rounded-lg transition-all group"
            >
              <Menu className="w-5 h-5 text-gray-400 group-hover:text-white transition-colors" />
            </button>

            <div className="relative">
              <button
                onClick={() => setShowMemberDropdown(!showMemberDropdown)}
                className="flex items-center gap-2 px-3 py-1.5 glass-subtle hover:bg-white/10 rounded-lg transition-all group"
              >
                {currentMember && (
                  <>
                    <span className="text-lg">{currentMember.color}</span>
                    <span className="text-sm font-medium text-white">{currentMember.name}</span>
                    <ChevronDown className="w-4 h-4 text-gray-400 group-hover:text-white transition-colors" />
                  </>
                )}
              </button>

              {showMemberDropdown && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="absolute top-full left-0 mt-2 w-48 glass border border-white/10 rounded-xl shadow-2xl overflow-hidden z-50"
                >
                  {teamMembers.map(member => (
                    <button
                      key={member.email}
                      onClick={() => selectMember(member)}
                      className="w-full px-4 py-3 text-left hover:bg-white/10 transition-all flex items-center gap-3 group"
                    >
                      <span className="text-xl">{member.color}</span>
                      <div>
                        <p className="text-sm font-medium text-white">{member.name}</p>
                        <p className="text-xs text-gray-400">{member.role}</p>
                      </div>
                      {currentMember?.email === member.email && (
                        <Check className="w-4 h-4 text-green-500 ml-auto" />
                      )}
                    </button>
                  ))}
                </motion.div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs px-3 py-1.5 bg-gradient-to-r from-emerald-500/20 to-teal-500/20 text-emerald-400 rounded-full font-medium border border-emerald-500/20 shimmer">
              GPT-4 Turbo
            </span>
          </div>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto">
          <div className="max-w-3xl mx-auto px-4">
            {messages.length === 0 ? (
              <div className="h-full flex items-center justify-center py-20">
                <div className="text-center">
                  <motion.div
                    initial={{ scale: 0.9, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ duration: 0.3 }}
                    className="w-20 h-20 mx-auto mb-6 bg-gradient-to-br from-purple-600 to-pink-600 rounded-2xl flex items-center justify-center shadow-2xl shadow-purple-600/30 animate-glow"
                  >
                    <Sparkles className="w-10 h-10 text-white" />
                  </motion.div>
                  <h1 className="text-3xl font-bold gradient-text mb-2">ProHunt AI Assistant</h1>
                  <p className="text-gray-400 text-lg">Your intelligent startup companion</p>

                  <div className="grid grid-cols-2 gap-3 mt-8 max-w-md mx-auto">
                    {[
                      { icon: <Zap />, text: "Analyze our metrics" },
                      { icon: <MessageSquare />, text: "Draft an email" },
                      { icon: <ArrowUpRight />, text: "Growth strategies" },
                      { icon: <User />, text: "Team updates" }
                    ].map((item, i) => (
                      <motion.button
                        key={i}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.1 }}
                        className="p-4 glass-subtle hover:bg-white/10 rounded-xl text-left transition-all group border border-white/5 hover:border-purple-500/30"
                        onClick={() => setInput(item.text)}
                      >
                        <div className="text-gray-400 mb-2 group-hover:text-white transition-colors">
                          {item.icon}
                        </div>
                        <p className="text-sm text-gray-300">{item.text}</p>
                      </motion.button>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-8 space-y-6">
                {messages.map((message, index) => (
                  <motion.div
                    key={message.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3 }}
                    className={`flex gap-4 ${message.type === 'user' ? 'justify-end' : ''}`}
                  >
                    {message.type === 'ai' && (
                      <div className="flex-shrink-0">
                        <div className="w-8 h-8 bg-gradient-to-br from-purple-600 to-pink-600 rounded-lg flex items-center justify-center shadow-lg shadow-purple-600/20">
                          <Bot className="w-5 h-5 text-white" />
                        </div>
                      </div>
                    )}

                    <div className={`flex-1 max-w-2xl ${message.type === 'user' ? 'flex justify-end' : ''}`}>
                      <div className={`inline-block ${message.type === 'user' ? 'order-1' : ''}`}>
                        {message.type === 'user' && message.member && (
                          <div className="flex items-center gap-2 mb-1 justify-end">
                            <span className="text-xs text-gray-400">{message.member.name}</span>
                            <span>{message.member.color}</span>
                          </div>
                        )}

                        <div className={`rounded-2xl px-4 py-3 ${
                          message.type === 'user'
                            ? 'glass-subtle text-white border border-white/5'
                            : 'bg-transparent text-gray-100'
                        }`}>
                          <ReactMarkdown className="prose prose-invert prose-sm max-w-none">
                            {message.content}
                          </ReactMarkdown>
                        </div>

                        {message.type === 'ai' && (
                          <div className="flex items-center gap-1 mt-2">
                            <button
                              onClick={() => copyMessage(message.content)}
                              className="p-1.5 hover:bg-white/5 rounded-lg transition-all text-gray-400 hover:text-white group">
                              <Copy className="w-4 h-4 group-hover:scale-110 transition-transform" />
                            </button>
                            <button className="p-1.5 hover:bg-white/5 rounded-lg transition-all text-gray-400 hover:text-green-400 group">
                              <ThumbsUp className="w-4 h-4 group-hover:scale-110 transition-transform" />
                            </button>
                            <button className="p-1.5 hover:bg-white/5 rounded-lg transition-all text-gray-400 hover:text-red-400 group">
                              <ThumbsDown className="w-4 h-4 group-hover:scale-110 transition-transform" />
                            </button>
                            <button className="p-1.5 hover:bg-white/5 rounded-lg transition-all text-gray-400 hover:text-purple-400 group">
                              <RotateCw className="w-4 h-4 group-hover:rotate-180 transition-transform" />
                            </button>
                          </div>
                        )}
                      </div>
                    </div>

                    {message.type === 'user' && message.member && (
                      <div className="flex-shrink-0 order-2">
                        <div className="w-8 h-8 glass-subtle rounded-lg flex items-center justify-center border border-white/5">
                          <span className="text-lg">{message.member.color}</span>
                        </div>
                      </div>
                    )}
                  </motion.div>
                ))}

                {isTyping && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="flex gap-4"
                  >
                    <div className="w-8 h-8 bg-gradient-to-br from-purple-600 to-pink-600 rounded-lg flex items-center justify-center shadow-lg shadow-purple-600/20">
                      <Bot className="w-5 h-5 text-white" />
                    </div>
                    <div className="flex items-center gap-1 px-4 py-3">
                      <div className="loading-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                      </div>
                    </div>
                  </motion.div>
                )}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* Input Area */}
        <div className="border-t border-white/5 glass-subtle">
          <div className="max-w-3xl mx-auto p-4">
            <div className="relative flex items-end gap-3 glass rounded-2xl px-4 py-3 border border-white/10 focus-within:border-purple-500/50 focus-within:shadow-lg focus-within:shadow-purple-500/10 transition-all">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={handleInputChange}
                onKeyDown={handleKeyPress}
                placeholder="Message ProHunt AI..."
                className="flex-1 bg-transparent text-white placeholder-gray-500 outline-none resize-none max-h-[200px] leading-relaxed"
                rows={1}
                disabled={!currentMember}
              />

              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={sendMessage}
                disabled={!currentMember || !input.trim()}
                className={`p-2 rounded-lg transition-all ${
                  input.trim()
                    ? 'btn-premium text-white'
                    : 'bg-white/5 text-gray-500 cursor-not-allowed'
                }`}
              >
                <Send className="w-4 h-4" />
              </motion.button>
            </div>

            <p className="text-xs text-gray-500 text-center mt-3">
              ProHunt AI can make mistakes. Consider checking important info.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;