import { run, json } from "./process-runner.js";
import { ensure } from "./script-generator.js";
export function measure(p: any, expected: number) {
  const videos = p.streams.filter((s: any) => s.codec_type === "video");
  ensure(
    videos.length === 1 &&
      videos[0].codec_name === "h264" &&
      !p.streams.some((s: any) => s.codec_type === "audio"),
    "Expected silent H.264",
  );
  const { width, height, avg_frame_rate } = videos[0];
  ensure(/^\d+\/\d+$/.test(avg_frame_rate), "Invalid fps");
  const [n, d] = avg_frame_rate.split("/").map(Number),
    fps = n / d;
  const duration_s = Number(p.format.duration),
    file_size_bytes = Number(p.format.size);
  ensure(
    width === 1920 && height === 1080,
    "Expected 1920×1080, got " + width + "×" + height,
  );
  ensure(Math.abs(fps - 30) <= 1, "Expected 30±1 fps, got " + fps);
  ensure(
    duration_s >= 15 &&
      duration_s <= 30 &&
      Math.abs(duration_s - expected) <= 0.5,
    "Expected 15–30s and " + expected + "±0.5s, got " + duration_s,
  );
  ensure(
    Number.isInteger(file_size_bytes) &&
      file_size_bytes > 100000 &&
      file_size_bytes < 50000000,
    "Expected 100000 < bytes < 50000000, got " + file_size_bytes,
  );
  return { duration_s, resolution: "1920×1080", fps, file_size_bytes };
}
export function verify(
  cwd: string,
  expected: number,
  review_score: number,
  runner = run,
) {
  const r = runner(
    "ffprobe",
    [
      "-v",
      "error",
      "-show_entries",
      "format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate",
      "-of",
      "json",
      "output.mp4",
    ],
    cwd,
  );
  ensure(!r.status, "ffprobe failed " + r.stderr);
  return { ...measure(json(r), expected), review_score, exit_code: 0 };
}
