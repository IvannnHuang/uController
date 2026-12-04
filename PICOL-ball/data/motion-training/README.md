# Recorded motion checkpoint

> **Summary:** 33 accepted owner-recorded training trials for forehand/backhand/smash/dink.
> **Status:** practice dataset; independent validation pending. **Parent:** [checkpoint](../../docs/checkpoints/2026-12-03-M1-P2.md).
> **Next:** collect separate negative/validation trials in Motion Lab.

These are byte-for-byte copies of the accepted current-axis training trials from logs/motion-training at the 2026-12-03 checkpoint. Original local captures remain unchanged. manifest.json records counts and SHA-256 hashes. This snapshot contains 9 forehands and 8 each of the other three actions.

Live startup loads these seed records, then applies local trial files with the same IDs as overrides. New captures, excluded-attempt records, generated profiles and screenshots stay in ignored logs/. Generated profiles are rebuilt from accepted compatible training records; they are not required in Git. Local overrides can exclude a seed trial without modifying this snapshot.

Do not relabel these training examples as independent validation. Handedness/mounting metadata must match. No identifying video/audio or unrelated captures are included.
