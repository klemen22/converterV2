'use client';

import { useState } from 'react';
import { Download, Video, Image, Film, Camera, Music } from 'lucide-react';

type Platform = 'youtube' | 'instagram' | 'tiktok';

export default function Home() {
  const [activeTab, setActiveTab] = useState<Platform>('youtube');
  const [url, setUrl] = useState('');
  const [format, setFormat] = useState('mp4'); // youtube specific
  const [resolution, setResolution] = useState('1080p'); // youtube specific
  const [instaType, setInstaType] = useState('video'); // instagram specific
  
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [downloadFilename, setDownloadFilename] = useState('');

  // PHASE 1: Conversion (triggers download on the server)
  const handleConvert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url) return;

    setLoading(true);
    setStatusMessage('Downloading... Please wait.');
    setDownloadFilename('');

    let endpoint = `/api/${activeTab}/convert`;
    let payload: any = { url };

    if (activeTab === 'youtube') {
      payload.format = format;
      payload.resolution = format === 'mp4' ? resolution : null;
    } else if (activeTab === 'instagram') {
      payload.type = instaType;
    }

    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const data = await res.json();

      if (res.ok && data.status === 'success') {
        setStatusMessage('Conversion successful! File is ready for download.');
        setDownloadFilename(data.filename);
      } else {
        setStatusMessage(`Error: ${data.message || 'Something went wrong.'}`);
      }
    } catch (error) {
      setStatusMessage('Failed to communicate with the server.');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  // PHASE 2: Download file to client device + automatic cleanup
  const handleDownloadAndClean = async () => {
    if (!downloadFilename) return;

    setStatusMessage('Downloading file...');

    try {
      // Trigger file download
      const downloadRes = await fetch(`/api/${activeTab}/download`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: downloadFilename }),
      });

      if (!downloadRes.ok) throw new Error('Download failed.');

      const blob = await downloadRes.blob();
      const downloadUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = downloadUrl;
      a.download = downloadFilename;
      document.body.appendChild(a);
      a.click();
      a.remove();

      setStatusMessage('Download complete!');

      // Immediate deletion from the server to save space
      await fetch(`/api/${activeTab}/delete`, {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: downloadFilename }),
      });

      setDownloadFilename('');
      setUrl('');
      setStatusMessage('Ready for another download.');
    } catch (error) {
      setStatusMessage('Error downloading the file.');
      console.error(error);
    }
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-start p-6 md:p-24 bg-zinc-950 text-zinc-50 font-sans">
      {/* Header */}
      <div className="max-w-xl w-full text-center space-y-3 mb-10">
        <h1 className="text-4xl font-extrabold tracking-tight bg-gradient-to-r from-red-400 via-purple-400 to-indigo-400 bg-clip-text text-transparent">
          Media Converter
        </h1>
        <p className="text-zinc-400 text-sm">
          A simple tool to download media from YouTube, Instagram, and TikTok.
        </p>
      </div>

      {/* Main Card */}
      <div className="max-w-xl w-full bg-zinc-900/60 border border-zinc-800/80 rounded-2xl p-6 backdrop-blur-md shadow-xl">
        
        {/* Tab Buttons */}
        <div className="grid grid-cols-3 gap-2 bg-zinc-950 p-1.5 rounded-xl mb-6 border border-zinc-800/40">
          <button
            onClick={() => { setActiveTab('youtube'); setDownloadFilename(''); setStatusMessage(''); }}
            className={`flex items-center justify-center gap-2 py-2.5 text-sm font-medium rounded-lg transition-all ${
              activeTab === 'youtube' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Film size={16} /> YouTube
          </button>
          <button
            onClick={() => { setActiveTab('instagram'); setDownloadFilename(''); setStatusMessage(''); }}
            className={`flex items-center justify-center gap-2 py-2.5 text-sm font-medium rounded-lg transition-all ${
              activeTab === 'instagram' ? 'bg-pink-500/10 text-pink-400 border border-pink-500/20' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Camera size={16} /> Instagram
          </button>
          <button
            onClick={() => { setActiveTab('tiktok'); setDownloadFilename(''); setStatusMessage(''); }}
            className={`flex items-center justify-center gap-2 py-2.5 text-sm font-medium rounded-lg transition-all ${
              activeTab === 'tiktok' ? 'bg-indigo-500/10 text-indigo-400 border border-indigo-500/20' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Music size={16} /> TikTok
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleConvert} className="space-y-5">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">
              URL Link
            </label>
            <input
              type="url"
              required
              placeholder={`Paste ${activeTab} link here...`}
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={loading || !!downloadFilename}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3 text-sm text-zinc-100 placeholder-zinc-600 focus:outline-none focus:border-zinc-700 disabled:opacity-50 transition-colors"
            />
          </div>

          {/* YouTube Specific Settings */}
          {activeTab === 'youtube' && (
            <div className="grid grid-cols-2 gap-4 bg-zinc-950/40 p-4 rounded-xl border border-zinc-800/40">
              <div>
                <label className="block text-xs text-zinc-400 mb-1.5">Format</label>
                <select
                  value={format}
                  onChange={(e) => setFormat(e.target.value)}
                  disabled={loading || !!downloadFilename}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-lg p-2 text-sm text-zinc-300 focus:outline-none"
                >
                  <option value="mp4">Video (MP4)</option>
                  <option value="mp3">Audio (MP3)</option>
                </select>
              </div>
              {format === 'mp4' && (
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Resolution</label>
                  <select
                    value={resolution}
                    onChange={(e) => setResolution(e.target.value)}
                    disabled={loading || !!downloadFilename}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-lg p-2 text-sm text-zinc-300 focus:outline-none"
                  >
                    <option value="1080p">1080p</option>
                    <option value="720p">720p</option>
                    <option value="480p">480p</option>
                    <option value="144p">144p</option>
                  </select>
                </div>
              )}
            </div>
          )}

          {/* Instagram Specific Settings */}
          {activeTab === 'instagram' && (
            <div className="bg-zinc-950/40 p-4 rounded-xl border border-zinc-800/40">
              <label className="block text-xs text-zinc-400 mb-2">Content Type</label>
              <div className="flex gap-4">
                <label className="flex items-center gap-2 text-sm text-zinc-300 cursor-pointer">
                  <input
                    type="radio"
                    name="instaType"
                    value="video"
                    checked={instaType === 'video'}
                    onChange={() => setInstaType('video')}
                    disabled={loading || !!downloadFilename}
                    className="accent-pink-500"
                  />
                  <Video size={16} className="text-zinc-500" /> Video
                </label>
                <label className="flex items-center gap-2 text-sm text-zinc-300 cursor-pointer">
                  <input
                    type="radio"
                    name="instaType"
                    value="picture"
                    checked={instaType === 'picture'}
                    onChange={() => setInstaType('picture')}
                    disabled={loading || !!downloadFilename}
                    className="accent-pink-500"
                  />
                  <Image size={16} className="text-zinc-500" /> Picture / Carousel
                </label>
              </div>
            </div>
          )}

          {/* Action Buttons */}
          {!downloadFilename ? (
            <button
              type="submit"
              disabled={loading || !url}
              className="w-full bg-zinc-100 hover:bg-zinc-200 text-zinc-950 font-semibold text-sm py-3 px-4 rounded-xl transition-colors disabled:opacity-50 disabled:hover:bg-zinc-100 flex items-center justify-center gap-2"
            >
              {loading ? (
                <div className="w-5 h-5 border-2 border-zinc-950 border-t-transparent rounded-full animate-spin" />
              ) : (
                'Convert Media'
              )}
            </button>
          ) : (
            <button
              type="button"
              onClick={handleDownloadAndClean}
              className="w-full bg-emerald-500 hover:bg-emerald-600 text-white font-semibold text-sm py-3 px-4 rounded-xl transition-colors flex items-center justify-center gap-2 animate-pulse"
            >
              <Download size={18} /> Download to Device
            </button>
          )}
        </form>

        {/* Status Message */}
        {statusMessage && (
          <div className="mt-6 p-3 bg-zinc-950 border border-zinc-800 rounded-xl text-center">
            <p className="text-xs text-zinc-400 font-mono">{statusMessage}</p>
          </div>
        )}
      </div>
    </main>
  );
}