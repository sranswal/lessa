/* The Flutter bridge sends Gemini PCM only. This client never publishes a mic. */
class LessaLiveAvatar {
  constructor(mediaJson, onEvent) {
    this.media = JSON.parse(mediaJson);
    this.onEvent = onEvent;
    this.tracks = new MediaStream();
    this.pending = [];
    this.size = 0;
    this.muted = false;
    this.gated = true;
    this.closed = false;
    this.wantsListening = false;
    this.startedAt = performance.now();
    this.trace = new URLSearchParams(globalThis.location?.search).get('teacherDiagnostics') === '1';
    this.deadline = setTimeout(() => this.fail('startup_timeout'), 15000);
    this.mark('start');
  }

  mark(event, detail = {}) {
    if (this.trace) performance.mark(`lessa:teacher:${event}`, {detail});
  }

  report(type, fields = {}) {
    this.mark(type, fields);
    this.onEvent(JSON.stringify({type, ms: Math.round(performance.now() - this.startedAt), ...fields}));
  }

  async start(video) {
    if (this.closed || this.video) return;
    this.video = video;
    video.autoplay = true;
    video.playsInline = true;
    video.muted = true;
    video.style.cssText = 'width:100%;height:100%;object-fit:contain;background:#151426';
    video.setAttribute('aria-label', 'Live AI teacher video');
    video.srcObject = this.tracks;
    try {
      const {Room, RoomEvent} = await import(
        'https://cdn.jsdelivr.net/npm/livekit-client@2.25.0/dist/livekit-client.esm.mjs'
      );
      if (this.closed) return;
      const room = this.room = new Room();
      room.on(RoomEvent.TrackSubscribed, (track, _, participant) => {
        if (this.closed || participant.identity !== 'heygen') return;
        for (const old of this.tracks.getTracks()) {
          if (old.kind === track.kind) this.tracks.removeTrack(old);
        }
        this.tracks.addTrack(track.mediaStreamTrack);
        if (track.kind === 'video' && !this.hasFrame) {
          video.requestVideoFrameCallback(() => {
            if (this.closed) return;
            this.hasFrame = true;
            this.report('first_frame');
            this.checkReady();
          });
        }
        void video.play().catch(() => this.report('sound_required'));
        this.checkReady();
      });
      room.on(RoomEvent.TrackUnsubscribed, (track, _, participant) => {
        if (participant.identity === 'heygen' &&
            this.tracks.getTracks().includes(track.mediaStreamTrack)) this.fail('media_failure');
      });
      room.on(RoomEvent.Disconnected, () => this.fail('media_failure'));
      const socket = this.socket = new WebSocket(this.media.ws_url);
      socket.onmessage = ({data}) => this.receive(data);
      socket.onerror = () => this.fail('bridge_failure');
      socket.onclose = () => this.fail('provider_disconnected');
      await room.connect(this.media.livekit_url, this.media.livekit_client_token);
    } catch (_) {
      this.fail('media_failure');
    }
  }

  checkReady() {
    if (this.ready || !this.connected || !this.hasFrame ||
        !this.tracks.getAudioTracks().length) return;
    this.ready = true;
    clearTimeout(this.deadline);
    this.keepAlive = setInterval(() => this.send('session.keep_alive'), 120000);
    this.report('ready');
  }

  receive(raw) {
    if (this.closed) return;
    let message;
    try {
      message = JSON.parse(raw);
    } catch (_) {
      this.fail();
      return;
    }
    if (message.type === 'session.state_updated') {
      if (message.state === 'connected') {
        this.connected = true;
        this.checkReady();
      } else if (message.state === 'disconnected') {
        this.fail('provider_disconnected');
      }
    }
    if (message.type === 'error') this.fail();
    if (message.type === 'agent.state_updated' &&
        ['listening', 'idle', 'talking'].includes(message.new_state)) {
      this.mark(`provider_${message.new_state}`);
    }
    if (message.type === 'agent.audio_buffer_cleared' && message.source_event_id === this.clearId) {
      this.mark('interrupt_acknowledged');
      this.clearId = null;
      clearTimeout(this.clearDeadline);
      this.setListening(this.wantsListening);
      this.flush(this.sealed);
    }
    if (message.type === 'agent.audio_buffer_appended' &&
        message.source_event_id === this.utterance && !this.acknowledged) {
      this.acknowledged = true;
      this.report('audio_accepted');
    }
    if (this.utterance == null || message.source_event_id !== this.utterance) return;
    if (message.type === 'agent.speak_started' && !this.clearId) {
      const utterance = this.utterance;
      this.gated = false;
      this.updateOutput();
      this.report('speaking');
      this.video?.requestVideoFrameCallback?.((_, {presentedFrames} = {}) => {
        if (!this.closed && this.utterance === utterance) {
          this.report('frame_during_speech', {presentedFrames});
        }
      });
    }
    if (message.type === 'agent.speak_ended' || message.type === 'agent.speak_interrupted') {
      this.utterance = null;
      this.sealed = this.sentEnd = false;
      clearTimeout(this.finishDeadline);
      this.report('silent');
      this.setListening(this.wantsListening);
    }
  }

  send(type, fields = {}) {
    if (this.closed) return false;
    if (this.socket?.readyState !== WebSocket.OPEN || this.socket.bufferedAmount > 240000) {
      this.fail('bridge_failure');
      return false;
    }
    this.socket.send(JSON.stringify({type, ...fields}));
    return true;
  }

  append(base64) {
    if (!this.ready || this.closed || this.muted) return;
    // Gemini sends PCM16 mono at 24 kHz. Bound buffered speech to five seconds.
    let bytes;
    try { bytes = atob(base64); } catch (_) { this.fail(); return; }
    if (bytes.length % 2 || this.size + bytes.length > 240000) {
      this.fail();
      return;
    }
    if (!bytes.length) return;
    if (this.sealed) this.interrupt();
    if (!this.pending.length && !this.utterance) this.report('pcm_received');
    this.pending.push(bytes);
    this.size += bytes.length;
    this.flush(false);
  }

  flush(end) {
    if (this.clearId || this.closed || this.sentEnd) return;
    if (this.size && (end || this.size >= (this.utterance ? 48000 : 28800))) {
      const audio = btoa(this.pending.join(''));
      this.pending = [];
      this.size = 0;
      if (!this.utterance) {
        this.utterance = crypto.randomUUID();
        this.acknowledged = false;
        this.send('agent.stop_listening');
        this.listening = false;
        this.report('audio_sent');
      }
      this.send('agent.speak', {event_id: this.utterance, audio});
    }
    if (end && this.utterance) {
      this.sentEnd = true;
      this.send('agent.speak_end', {event_id: this.utterance});
      this.finishDeadline = setTimeout(() => this.fail('bridge_failure'), 45000);
    }
  }

  finish() {
    if (!this.ready || this.closed) return;
    this.sealed = true;
    this.flush(true);
    if (!this.utterance && !this.clearId) this.sealed = false;
  }

  setListening(listening) {
    this.wantsListening = listening;
    if (this.ready && !this.utterance && !this.clearId && this.listening !== listening) {
      this.listening = listening;
      this.send(listening ? 'agent.start_listening' : 'agent.stop_listening');
    }
  }

  interrupt() {
    if (!this.ready || this.closed) return;
    this.pending = [];
    this.size = 0;
    this.utterance = null;
    this.sealed = this.sentEnd = false;
    clearTimeout(this.finishDeadline);
    this.gated = true;
    this.updateOutput();
    this.mark('locally_muted_on_interrupt');
    this.report('silent');
    if (this.clearId) return;
    this.clearId = crypto.randomUUID();
    if (this.send('agent.interrupt', {event_id: this.clearId})) {
      this.clearDeadline = setTimeout(() => this.fail('bridge_failure'), 3000);
    }
  }

  present(behaviorJson) {
    const behavior = JSON.parse(behaviorJson);
    // Lite exposes listening and audio-driven speech. Attention, expression
    // and pen choreography have no physical controls on this provider.
    this.setListening(behavior.speech === 'listening' || behavior.speech === 'waiting');
  }

  setMuted(muted) {
    this.muted = muted;
    if (muted) this.interrupt();
    this.updateOutput();
  }

  enableSound() {
    this.updateOutput();
  }

  updateOutput() {
    if (!this.video || this.closed) return;
    this.video.muted = this.muted || this.gated;
    if (!this.video.muted) {
      void this.video.play().catch(() => {
        if (this.closed || this.video.muted) return;
        this.report('sound_required');
      });
    }
  }

  fail(reason = 'error') {
    if (this.closed) return;
    this.dispose();
    this.report(reason);
  }

  dispose() {
    if (this.closed) return;
    this.closed = true;
    const quality = this.trace ? this.video?.getVideoPlaybackQuality?.() : null;
    this.mark('stop', quality ? {
      totalFrames: quality.totalVideoFrames,
      droppedFrames: quality.droppedVideoFrames,
    } : {});
    clearTimeout(this.deadline);
    clearTimeout(this.clearDeadline);
    clearTimeout(this.finishDeadline);
    clearInterval(this.keepAlive);
    this.pending = [];
    if (this.video) {
      this.video.muted = true;
      this.video.pause();
      this.video.srcObject = null;
    }
    this.socket?.close();
    void this.room?.disconnect().catch(() => {});
  }
}

globalThis.LessaLiveAvatar = LessaLiveAvatar;
