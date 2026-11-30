const assert = require('node:assert/strict');
const {test} = require('node:test');

global.MediaStream = class {};
global.WebSocket = {OPEN: 1};
require('../web/live_teacher.js');

function renderer() {
  const events = [];
  const commands = [];
  const player = new global.LessaLiveAvatar('{}', (event) => events.push(JSON.parse(event)));
  player.ready = true;
  player.socket = {
    readyState: 1,
    bufferedAmount: 0,
    send: (command) => commands.push(JSON.parse(command)),
    close() {},
  };
  player.video = {muted: true, play: async () => {}, pause() {}};
  return {player, commands, events};
}

function audio(size) {
  return Buffer.alloc(size, 7).toString('base64');
}

test('buffers and seals Gemini PCM, gates audio to correlated speech and resets after drain', () => {
  const {player, commands, events} = renderer();
  try {
    player.append(audio(12000));
    assert.equal(commands.length, 0);
    player.append(audio(16800));
    const speak = commands.at(-1);
    assert.equal(speak.type, 'agent.speak');
    assert.equal(Buffer.from(speak.audio, 'base64').length, 28800);
    assert.equal(player.video.muted, true);
    player.receive(JSON.stringify({type: 'agent.speak_started', source_event_id: 'stale'}));
    assert.equal(player.video.muted, true);
    player.receive(JSON.stringify({type: 'agent.speak_started', source_event_id: speak.event_id}));
    assert.equal(player.video.muted, false);
    assert.equal(events.at(-1).type, 'speaking');
    player.finish();
    assert.equal(commands.at(-1).type, 'agent.speak_end');
    player.receive(JSON.stringify({type: 'agent.speak_ended', source_event_id: speak.event_id}));
    player.append(audio(4000));
    player.finish();
    assert.equal(commands.at(-1).type, 'agent.speak_end');
    assert.notEqual(commands.at(-1).event_id, speak.event_id);
  } finally {
    player.dispose();
  }
});

test('interrupt mutes locally, discards queued speech and ignores stale provider events', () => {
  const {player, commands} = renderer();
  try {
    player.append(audio(28800));
    const first = commands.at(-1).event_id;
    player.append(audio(12000));
    player.interrupt();
    const interrupt = commands.at(-1);
    assert.equal(interrupt.type, 'agent.interrupt');
    const commandCount = commands.length;
    player.interrupt();
    assert.equal(commands.length, commandCount);
    assert.equal(player.video.muted, true);
    player.receive(JSON.stringify({type: 'agent.speak_started', source_event_id: first}));
    assert.equal(player.video.muted, true);
    player.append(audio(28800));
    assert.equal(commands.at(-1), interrupt);
    player.receive(JSON.stringify({type: 'agent.audio_buffer_cleared', source_event_id: interrupt.event_id}));
    assert.equal(commands.at(-1).type, 'agent.speak');
    assert.notEqual(commands.at(-1).event_id, first);
    assert.equal(Buffer.from(commands.at(-1).audio, 'base64').length, 28800);
    const fresh = commands.at(-1).event_id;
    player.receive(JSON.stringify({type: 'agent.speak_started', source_event_id: fresh}));
    player.receive(JSON.stringify({type: 'agent.speak_ended', source_event_id: first}));
    assert.equal(player.video.muted, false);
    player.setMuted(true);
    player.append(audio(28800));
    assert.equal(player.size, 0);
  } finally {
    player.dispose();
  }
});

test('requires a decoded frame and audio track, then tears down and permits a fresh session', () => {
  const first = renderer();
  const next = renderer();
  try {
    const {player, events} = first;
    player.ready = false;
    player.tracks = {getAudioTracks: () => []};
    player.receive(JSON.stringify({type: 'session.state_updated', state: 'connected'}));
    assert.equal(player.ready, false);
    player.hasFrame = true;
    player.checkReady();
    assert.equal(player.ready, false);
    player.tracks = {getAudioTracks: () => [{}]};
    player.checkReady();
    assert.equal(player.ready, true);
    assert.equal(events.at(-1).type, 'ready');
    player.fail();
    assert.equal(player.closed, true);
    assert.equal(player.video.srcObject, null);
    assert.equal(player.video.muted, true);
    assert.equal(events.at(-1).type, 'error');
    player.append(audio(28800));
    assert.equal(first.commands.length, 0);
    next.player.append(audio(28800));
    assert.equal(next.commands.at(-1).type, 'agent.speak');
  } finally {
    first.player.dispose();
    next.player.dispose();
  }
});

test('diagnostic marks are opt-in and contain playback metadata only', () => {
  global.location = {search: '?teacherDiagnostics=1'};
  const {player, commands} = renderer();
  try {
    player.video.getVideoPlaybackQuality = () => ({totalVideoFrames: 30, droppedVideoFrames: 2});
    player.append(audio(28800));
    player.interrupt();
    player.receive(JSON.stringify({
      type: 'agent.audio_buffer_cleared', source_event_id: commands.at(-1).event_id,
    }));
    player.dispose();
    const marks = performance.getEntriesByType('mark')
      .filter(entry => entry.name.startsWith('lessa:teacher:'));
    assert.deepEqual(marks.map(entry => entry.name.split(':').at(-1)), [
      'start', 'pcm_received', 'audio_sent', 'locally_muted_on_interrupt',
      'silent', 'interrupt_acknowledged', 'stop',
    ]);
    assert.deepEqual(marks.map(entry => entry.detail), [
      {}, {}, {}, {}, {}, {}, {totalFrames: 30, droppedFrames: 2},
    ]);
  } finally {
    player.dispose();
    delete global.location;
  }
});
