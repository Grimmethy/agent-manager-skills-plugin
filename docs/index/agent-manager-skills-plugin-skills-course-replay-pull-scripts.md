# agent-manager-skills-plugin: skills/course-replay-pull/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## collect

- `skills/course-replay-pull/scripts/collect_send_compact.js` -- JavaScript snippet scrolling a Zoom transcript and POSTing the text to a local receiver.
- `skills/course-replay-pull/scripts/collect_zoom_transcript.js` -- JavaScript snippet collecting a Zoom transcript by scrolling and providing a second step to POST it.

## recv

- `skills/course-replay-pull/scripts/recv_multi.py` -- Python script running a local HTTP server that writes received POST bodies to a specified output directory.
- `skills/course-replay-pull/scripts/recv_once.py` -- Python script running a local HTTP server that writes one received POST body to a file and shuts down.
<!-- wiki-index:end -->
