import React, { useState, useRef } from "react";
import { Mic, Square, Loader, CheckCircle, AlertTriangle } from "lucide-react";

export const VoiceSandbox: React.FC = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const mediaRecorder = useRef<MediaRecorder | null>(null);
  const audioChunks = useRef<Blob[]>([]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      // Request standard audio types if possible
      mediaRecorder.current = new MediaRecorder(stream);
      audioChunks.current = [];

      mediaRecorder.current.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunks.current.push(event.data);
        }
      };

      mediaRecorder.current.onstop = () => {
        const audioBlob = new Blob(audioChunks.current, { type: "audio/webm" });
        const url = URL.createObjectURL(audioBlob);
        setAudioUrl(url);
        submitAudio(audioBlob);
      };

      mediaRecorder.current.start();
      setIsRecording(true);
      setError(null);
      setResult(null);
    } catch (err: any) {
      setError(`Failed to access microphone: ${err.message}`);
    }
  };

  const stopRecording = () => {
    if (mediaRecorder.current && isRecording) {
      mediaRecorder.current.stop();
      mediaRecorder.current.stream.getTracks().forEach(track => track.stop());
      setIsRecording(false);
    }
  };

  const submitAudio = async (blob: Blob) => {
    setIsProcessing(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("audio", blob, "recording.webm");

      const response = await fetch(`${import.meta.env.VITE_API_BASE_URL}/voice-test`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || "Voice processing failed");
      }

      const data = await response.json();
      setResult(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">Voice Sandbox</h1>
        <p className="text-text-secondary mt-1">Record a voice query to test the Target Agent and Evaluation pipeline end-to-end.</p>
      </div>

      <div className="bg-surface border border-border rounded-lg p-8 flex flex-col items-center justify-center min-h-[300px]">
        {error && (
          <div className="mb-6 p-4 bg-danger/10 text-danger border border-danger/20 rounded flex items-center gap-3 w-full">
            <AlertTriangle className="w-5 h-5 shrink-0" />
            <p className="text-sm">{error}</p>
          </div>
        )}

        {!isRecording && !isProcessing && (
          <button
            onClick={startRecording}
            className="w-24 h-24 rounded-full bg-primary/10 border-2 border-primary text-primary flex flex-col items-center justify-center hover:bg-primary/20 transition-all shadow-[0_0_30px_rgba(var(--color-primary),0.2)]"
          >
            <Mic className="w-8 h-8 mb-1" />
            <span className="text-xs font-semibold uppercase tracking-wider">Record</span>
          </button>
        )}

        {isRecording && (
          <div className="flex flex-col items-center gap-6">
            <div className="w-24 h-24 rounded-full bg-danger/10 border-2 border-danger text-danger flex items-center justify-center animate-pulse">
              <Mic className="w-10 h-10" />
            </div>
            <button
              onClick={stopRecording}
              className="flex items-center gap-2 px-6 py-2.5 bg-danger text-white rounded font-medium shadow-lg shadow-danger/20 hover:bg-danger/90 transition-colors"
            >
              <Square className="w-4 h-4 fill-current" />
              Stop Recording
            </button>
          </div>
        )}

        {isProcessing && (
          <div className="flex flex-col items-center gap-4 text-text-secondary">
            <Loader className="w-10 h-10 animate-spin text-primary" />
            <p className="animate-pulse">Processing audio through Groq Whisper & Agent pipeline...</p>
          </div>
        )}
      </div>

      {result && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-surface border border-border rounded-lg p-6 flex flex-col gap-4">
            <h3 className="font-semibold text-text-primary flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-success" />
              Agent Interaction
            </h3>
            
            <div className="flex flex-col gap-1">
              <span className="text-xs text-text-secondary uppercase tracking-wider font-semibold">Your Audio</span>
              {audioUrl && (
                <audio controls src={audioUrl} className="w-full h-10 mt-1 mb-2" />
              )}
            </div>

            <div className="flex flex-col gap-1">
              <span className="text-xs text-text-secondary uppercase tracking-wider font-semibold">Transcript (Groq STT)</span>
              <div className="p-3 bg-surface-elevated rounded border border-border text-sm">
                "{result.transcript}"
              </div>
            </div>

            <div className="flex flex-col gap-1">
              <span className="text-xs text-text-secondary uppercase tracking-wider font-semibold">Agent Response</span>
              <div className="p-3 bg-primary/5 rounded border border-primary/20 text-sm text-text-primary">
                "{result.agent_response}"
              </div>
            </div>
          </div>

          <div className="bg-surface border border-border rounded-lg p-6 flex flex-col gap-4">
            <h3 className="font-semibold text-text-primary">Evaluation Result</h3>
            
            {result.evaluation ? (
              <div className="flex flex-col gap-4">
                <div className="flex items-center gap-4">
                  <div className={`text-3xl font-mono font-bold ${result.evaluation.passed ? 'text-success' : 'text-danger'}`}>
                    {result.evaluation.score}/100
                  </div>
                  <div className={`px-3 py-1 rounded text-xs font-semibold uppercase ${result.evaluation.passed ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'}`}>
                    {result.evaluation.status}
                  </div>
                </div>

                <div className="flex flex-col gap-1">
                  <span className="text-xs text-text-secondary uppercase tracking-wider font-semibold">Reasoning</span>
                  <div className="text-sm text-text-primary">
                    {result.evaluation.reason}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-sm text-text-secondary italic">No evaluation available.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
