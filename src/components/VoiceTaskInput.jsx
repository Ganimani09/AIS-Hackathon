import { useState, useRef } from 'react';
import axios from 'axios';
import { supabase } from '../supabaseClient';
import { Mic, Loader2 } from 'lucide-react';

export default function VoiceTaskInput({ onTaskCreated }) {
  const [recording, setRecording] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [statusText, setStatusText] = useState('Нажмите для голосового ввода');
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(chunksRef.current, { type: 'audio/webm' });
        await handleUpload(audioBlob);
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorder.start();
      setRecording(true);
      setStatusText('Слушаю... Нажмите еще раз для остановки');
    } catch (err) {
      console.error('Recording error:', err);
      setStatusText('Ошибка микрофона');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop();
      setRecording(false);
      setProcessing(true);
    }
  };

  const handleUpload = async (blob) => {
    setStatusText('Загрузка в Supabase Storage...');
    const fileName = `voice_${Date.now()}.webm`;
    
    try {
      // 1. Upload to Supabase Bucket 'voice-tasks'
      const { data, error } = await supabase.storage
        .from('voice-tasks')
        .upload(fileName, blob);

      if (error) throw error;

      // 2. Get Public URL
      const { data: urlData } = supabase.storage
        .from('voice-tasks')
        .getPublicUrl(fileName);
      
      const publicUrl = urlData.publicUrl;

      // 3. Send URL to Backend for Whisper
      setStatusText('Обработка Whisper API...');
      const res = await axios.post('/api/tasks/whisper-supabase', { url: publicUrl });
      
      setStatusText(`Распознано: "${res.data.transcript}"`);
      if (onTaskCreated) onTaskCreated();
    } catch (err) {
      console.error('Upload failed:', err);
      setStatusText('Ошибка загрузки или обработки');
    } finally {
      setProcessing(false);
      setTimeout(() => setStatusText('Нажмите для голосового ввода'), 3000);
    }
  };

  const handleClick = () => {
    if (recording) stopRecording();
    else if (!processing) startRecording();
  };

  return (
    <div 
      onClick={handleClick}
      className={`glass-panel flex items-center gap-3 p-3 cursor-pointer transition-transform hover:scale-[1.02] ${
        recording ? 'ring-2 ring-red-500' : ''
      }`}
    >
      <div className={`p-3 rounded-full flex items-center justify-center transition-colors ${
        recording ? 'bg-red-500/20 text-red-500' : 
        processing ? 'bg-blue-500/20 text-blue-500' : 
        'bg-white/5 text-slate-300'
      }`}>
        {processing ? (
          <Loader2 className="w-6 h-6 animate-spin" />
        ) : (
          <Mic className={`w-6 h-6 ${recording ? 'animate-pulse' : ''}`} />
        )}
      </div>
      <div>
        <h3 className="text-sm font-semibold m-0">Cloud AI Assistant</h3>
        <p className="text-xs text-slate-400 m-0">{statusText}</p>
      </div>
    </div>
  );
}
