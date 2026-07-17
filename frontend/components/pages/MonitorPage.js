// Monitor Page — Upload audio for cough detection with session management
import { useState } from 'react';
import { Card, Label, SeverityBadge, EmptyState } from '../ui/Card';
import { useToast } from '../ui/Toast';
import { colors } from '../../lib/tokens';
import { api } from '../../lib/api';
import { Upload, Mic, Activity, Loader, AlertTriangle, CheckCircle } from 'lucide-react';

const MonitorPage = ({ sessionId, setSessionId, sessionActive, setSessionActive, onCoughDetected }) => {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [drag, setDrag] = useState(false);
  const toast = useToast();

  const handleFile = f => {
    if (!f) return;
    const valid = ['audio/wav', 'audio/mpeg', 'audio/ogg', 'audio/webm', 'audio/x-wav', 'audio/mp3'];
    if (!valid.includes(f.type) && !f.name.match(/\.(wav|mp3|ogg|webm)$/i)) {
      toast.error('Please upload a WAV, MP3, OGG, or WebM audio file.');
      return;
    }
    setFile(f);
    setResult(null);
  };

  const toggleSession = async () => {
    if (sessionActive) {
      try {
        await api.endSession(sessionId);
        setSessionActive(false);
        setSessionId(null);
        toast.success('Monitoring session ended and saved.');
      } catch (err) {
        console.error(err);
        toast.error('Failed to end session: ' + err.message);
      }
    } else {
      try {
        const data = await api.startSession();
        setSessionId(data.session_id);
        setSessionActive(true);
        toast.success('New monitoring session started.');
      } catch (err) {
        console.error(err);
        toast.error('Failed to start session: ' + err.message);
      }
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setLoading(true);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('file', file);
      if (sessionId) formData.append('session_id', sessionId);
      formData.append('save_to_db', 'true');

      const data = await api.uploadAudio(formData);
      setResult(data);

      if (data.cough_detected) {
        toast.warning(`${data.cough_count} cough event(s) detected.`);
        if (onCoughDetected) onCoughDetected();
      } else {
        toast.success('No cough detected in the audio sample.');
      }
    } catch (err) {
      console.error(err);
      toast.error('Failed to analyze audio: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-header-title">Cough Detection</h1>
          <div className="page-header-sub">Upload an audio file to detect cough events</div>
        </div>
        <div className="page-header-actions">
          <button
            onClick={toggleSession}
            className={`btn btn-md ${sessionActive ? 'btn-danger' : 'btn-success'}`}
          >
            <Mic size={16} />
            {sessionActive ? `End Session #${sessionId}` : 'Start New Session'}
          </button>
        </div>
      </div>

      <div className="grid-2 animate-in">
        {/* Upload panel */}
        <Card elevated>
          <Label>Upload Audio File</Label>
          <div
            className={`upload-zone ${drag ? 'drag-active' : ''}`}
            style={{ marginTop: 12 }}
            onDragOver={e => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={e => { e.preventDefault(); setDrag(false); handleFile(e.dataTransfer.files[0]); }}
            onClick={() => document.getElementById('audioInput').click()}
            role="button"
            tabIndex={0}
            aria-label="Upload audio file"
            onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') document.getElementById('audioInput').click(); }}
          >
            <div className="upload-zone-icon">
              <Upload size={22} color={colors.primary} />
            </div>
            <div className="upload-zone-title">
              {file ? file.name : 'Drop audio file here'}
            </div>
            <div className="upload-zone-subtitle">
              {file
                ? `${(file.size / 1024).toFixed(1)} KB · Click to change`
                : 'WAV, MP3, OGG, WebM · Max 100MB'}
            </div>
          </div>
          <input
            id="audioInput"
            type="file"
            accept=".wav,.mp3,.ogg,.webm,audio/*"
            style={{ display: 'none' }}
            onChange={e => handleFile(e.target.files[0])}
          />

          {file && (
            <button
              onClick={handleUpload}
              disabled={loading}
              className={`btn btn-lg btn-gradient`}
              style={{ width: '100%', marginTop: 16 }}
            >
              {loading ? (
                <><Loader size={16} className="spinner" /> Analyzing...</>
              ) : (
                'Run Detection'
              )}
            </button>
          )}

          {/* Model info */}
          <div className="info-box" style={{ marginTop: 20 }}>
            <Label>Model Info</Label>
            <div className="info-box-grid" style={{ marginTop: 8 }}>
              {[
                ['Architecture', 'SimpleCoughCNN'],
                ['Features', 'MFCC-V-A (3-channel)'],
                ['ROC-AUC', '0.9324'],
                ['Threshold', '0.90'],
              ].map(([k, v]) => (
                <div key={k} className="info-box-item">
                  <label>{k}</label>
                  <span>{v}</span>
                </div>
              ))}
            </div>
          </div>
        </Card>

        {/* Results panel */}
        <Card elevated>
          <Label>Detection Results</Label>
          {!result && !loading && (
            <EmptyState icon={Activity} text="Upload a file to see results" />
          )}
          {loading && (
            <div className="loading-center">
              <Loader size={32} className="spinner" color={colors.primary} />
              <div className="loading-text" style={{ color: colors.primary }}>Processing audio...</div>
              <div className="loading-subtext">Extracting MFCC features</div>
            </div>
          )}
          {result && (
            <div style={{ marginTop: 12 }}>
              {/* Summary */}
              <div className={`result-banner ${result.cough_detected ? 'result-banner-detected' : 'result-banner-clear'}`}>
                {result.cough_detected
                  ? <AlertTriangle size={18} color={colors.error} />
                  : <CheckCircle size={18} color={colors.success} />}
                <div>
                  <div style={{
                    fontSize: 14, fontWeight: 700,
                    color: result.cough_detected ? colors.error : colors.success
                  }}>
                    {result.cough_detected ? `${result.cough_count} Cough Events Detected` : 'No Cough Detected'}
                  </div>
                  <div style={{ fontSize: 12, color: '#64748B' }}>
                    Duration: {result.audio_duration?.toFixed(1) || 0}s · Processed in {result.processing_time_ms}ms
                  </div>
                </div>
              </div>

              {/* Events list */}
              {result.cough_events && result.cough_events.length > 0 ? (
                result.cough_events.map((e, i) => {
                  const conf = e.confidence !== undefined ? e.confidence : e.audio_prob || 0.0;
                  const start = e.timestamp_start !== undefined ? e.timestamp_start : e.offset_start || 0.0;
                  const end = e.timestamp_end !== undefined ? e.timestamp_end : e.offset_end || 0.0;
                  return (
                    <div key={i} className="result-event-row">
                      <div>
                        <div style={{ fontSize: 12, color: '#64748B' }}>
                          {start.toFixed(1)}s – {end.toFixed(1)}s
                        </div>
                        <div style={{ fontSize: 13, color: '#0F172A', fontWeight: 600 }}>
                          {e.intensity_db !== undefined ? `${e.intensity_db.toFixed(1)} dB` : 'N/A'}
                        </div>
                      </div>
                      <SeverityBadge severity={e.severity || 'mild'} />
                      <div style={{ fontSize: 12, color: '#64748B' }}>
                        {(conf * 100).toFixed(0)}%
                      </div>
                    </div>
                  );
                })
              ) : (
                <div style={{ textAlign: 'center', padding: '16px 0', color: '#64748B', fontSize: 12 }}>
                  No segment timeline details available
                </div>
              )}

              {/* Timeline visualization */}
              {result.audio_duration && result.cough_events && (
                <div style={{ marginTop: 16 }}>
                  <Label>Timeline ({result.audio_duration.toFixed(1)}s)</Label>
                  <div className="timeline-bar" style={{ marginTop: 8 }}>
                    {result.cough_events.map((e, i) => {
                      const start = e.timestamp_start !== undefined ? e.timestamp_start : e.offset_start || 0.0;
                      const end = e.timestamp_end !== undefined ? e.timestamp_end : e.offset_end || 0.0;
                      return (
                        <div key={i} className="timeline-segment" style={{
                          left: `${(start / result.audio_duration) * 100}%`,
                          width: `${((end - start) / result.audio_duration) * 100}%`,
                          background: e.severity === 'severe' ? colors.severe : e.severity === 'moderate' ? colors.moderate : colors.mild,
                        }} />
                      );
                    })}
                  </div>
                  <div className="timeline-labels">
                    <span>0s</span><span>{result.audio_duration.toFixed(1)}s</span>
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};

export default MonitorPage;
