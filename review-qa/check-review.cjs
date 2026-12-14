// Run with: node check-review.cjs PATH/TO/review.js [--copy-only]
// This checks UI event logic with fakes, not browser media decoding or permissions.
'use strict';
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const assert = require('node:assert/strict');
const { test } = require('node:test');

const args = process.argv.slice(2);
const copyOnly = args.includes('--copy-only');
const paths = args.filter(arg => arg !== '--copy-only');
if (paths.length !== 1) {
    console.error('Usage: node check-review.cjs PATH/TO/review.js [--copy-only]');
    process.exit(2);
}
const source = readFileSync(paths[0], 'utf8');

function element(dataset = {}) {
    const handlers = new Map();
    return {
        dataset, textContent: '',
        addEventListener(event, handler) {
            assert.ok(!handlers.has(event), 'Duplicate handler for ' + event);
            handlers.set(event, handler);
        },
        fire(event) {
            assert.ok(handlers.has(event), 'Missing handler for ' + event);
            return handlers.get(event)();
        }
    };
}

function page({ media = !copyOnly, clipboard } = {}) {
    const audio = Object.assign(element(), {
        currentTime: 0, starts: [], pauses: 0,
        async play() { this.starts.push(this.currentTime); },
        pause() { this.pauses++; }
    });
    const status = element();
    const buttons = [element({ start: '1.25', end: '3.5' }), element({ start: '9', end: '11' })];
    const notice = element({ copy: 'notice' });
    const report = element({ copy: 'report-text' });
    function field(value) {
        return {
            value, actions: [],
            focus() { this.actions.push('focus'); },
            select() { this.actions.push('select'); }
        };
    }
    const ids = {
        notice: field('Standup meeting: recording notice'),
        'report-text': field('Weekly report\n• 已完成')
    };
    if (media) Object.assign(ids, { 'meeting-audio': audio, 'audio-status': status });
    const selectors = { '[data-start]': media ? buttons : [], '[data-copy]': [notice, report] };
    const document = {
        getElementById: id => ids[id] ?? null,
        querySelectorAll: selector => selectors[selector] ?? []
    };
    runInNewContext(source, { document, navigator: { clipboard } }, { filename: paths[0], timeout: 1000 });
    async function tick(seconds) {
        audio.currentTime = seconds;
        await audio.fire('timeupdate');
    }
    return { audio, status, buttons, tick, notice, report, ids };
}

test('copy a notification with no audio player and confirm on the clicked button', async () => {
    const writes = [];
    const clipboard = { async writeText(text) { writes.push(text); } };
    const { notice, report, ids } = page({ media: false, clipboard });
    await notice.fire('click');
    assert.deepEqual(writes, [ids.notice.value]);
    assert.equal(notice.textContent, 'Copied');
    assert.equal(report.textContent, '');
    assert.deepEqual(ids.notice.actions, []);
});

test('copy the current full report including line breaks and Unicode', async () => {
    const writes = [];
    const clipboard = { async writeText(text) { writes.push(text); } };
    const { notice, report, ids } = page({ clipboard });
    const field = ids['report-text'];
    const original = field.value;
    await report.fire('click');
    field.value += '\n• Reviewed';
    await report.fire('click');
    assert.deepEqual(writes, [original, field.value]);
    assert.equal(report.textContent, 'Copied');
    assert.equal(notice.textContent, '');
    assert.deepEqual(field.actions, []);
});

for (const reason of ['unavailable', 'denied']) {
    test('select the requested field for manual copy when clipboard is ' + reason, async () => {
        const clipboard = reason === 'unavailable' ? undefined : {
            async writeText() { throw new Error('permission denied'); }
        };
        const { notice, report, ids } = page({ clipboard });
        for (const button of [notice, report]) {
            await button.fire('click');
            assert.deepEqual(ids[button.dataset.copy].actions, ['focus', 'select']);
            assert.equal(button.textContent, 'Press Ctrl+C or Command+C');
        }
    });
}
