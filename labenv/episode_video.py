"""Capture actual Isaac camera frames with action/physics-time provenance."""
from pathlib import Path


class EpisodeVideo:
    def __init__(self, backend, path, fps=10):
        import imageio_ffmpeg
        self.backend = backend
        self.path = Path(path)
        self.fps = fps
        self.frames = 0
        self.label = 'Initial laboratory state'
        self.provenance_caption = 'Skill-controlled robot | Scientific data replay'
        self.writer = imageio_ffmpeg.write_frames(str(self.path), (960,720), fps=fps,
            codec='libx264', pix_fmt_in='rgb24', pix_fmt_out='yuv420p',
            output_params=['-movflags','+faststart','-threads','2'], ffmpeg_log_level='error')
        self.writer.send(None)
        self.original_tick = backend.tick
        backend.tick = self.tick
        self.capture()

    @property
    def seconds(self):
        return self.frames/self.fps

    def tick(self):
        self.original_tick()
        if self.backend.physics_steps % 24 == 0:
            self.capture()

    def capture(self):
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont
        pixels = self.backend.camera.get_rgba()
        if pixels is None or not pixels.size:
            return
        picture = Image.fromarray(pixels[:,:,:3].astype(np.uint8))
        draw = ImageDraw.Draw(picture)
        font = ImageFont.load_default(size=19)
        draw.rectangle((0,0,960,65), fill=(18,38,34))
        draw.text((16,8),self.label[:105],font=font,fill='white')
        draw.text((16,35),f'Isaac physics: {self.backend.physics_steps/240:.1f} s | {self.provenance_caption}',font=font,fill=(190,220,205))
        self.writer.send(np.asarray(picture).tobytes())
        self.frames += 1
        # Atomic camera snapshot for the human console, independent of MP4 finalization.
        if self.frames % 5 == 0 or self.frames == 1:
            temporary = self.path.parent/'live-frame.tmp'
            picture.save(temporary, format='PNG')
            temporary.replace(self.path.parent/'live-frame.png')

    def close(self):
        self.backend.tick = self.original_tick
        self.writer.close()
        return dict(path=str(self.path), frames=self.frames, fps=self.fps,
                    duration_s=self.seconds, captured_every_physics_steps=24,
                    clock='Physics time only; inference and discrete-event instrument waits omitted')
