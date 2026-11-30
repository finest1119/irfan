"""Composite the small CPU review exports from page4 pilot scenes, audio and timed BM cards."""
import argparse
import json
import shutil
from babak_penerangan import frames as insert_frames
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT, FPS = 360, 640, 12
PILOTS = {
    "ED-01": ("di-belakang-tabir", "pilot_ed01", "logo_A.png", "Di Belakang Tabir",
              "#18343D", "#63CEB2", "Kelantan · 26 Nov 2026", "Ramalan risiko banjir JPS", 46),
    "SME-01": ("kita-buat-dia", "pilot_sme01", "logo_C.png", "Kita Buat Dia",
               "#193EAA", "#8AF0D6", "Terengganu · 17 Nov 2026", "Lebihan buah bermusim", 48),
}
FONT = HERE / "review-fonts" / "Montserrat-Bold.ttf"

def seconds(timecode):
    hours, minutes, seconds, millis = map(int, re.split(r'[:,]', timecode))
    return hours * 3600 + minutes * 60 + seconds + millis / 1000

def read_cards(path):
    cards = []
    for block in path.read_text().strip().split('\n\n'):
        _, times, *lines = block.splitlines()
        start, end = times.split(" --> ")
        cards.append((seconds(start), seconds(end), " ".join(lines)))
    return cards

def balance(draw, text, font):
    if draw.textlength(text, font=font) <= 292:
        return [text]
    words = text.split()
    splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return min(splits, key=lambda pair: max(draw.textlength(line, font=font) for line in pair))

def timestamp(seconds):
    ms=round(seconds*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def extended_cards(insert_dir, plan):
    split=plan["bingkai_potong"]/FPS
    shift=sum(scene["saat"] for scene in plan["babak"])
    result=[]
    for start,end,text in read_cards(insert_dir/"sari-kata-asal.srt"):
        if start<split<end:
            raise ValueError("The edit would interrupt a subtitle")
        offset=shift if start>=split else 0
        result.append((start+offset,end+offset,text))
    offset=split
    for scene in plan["babak"]:
        assert len(scene["masa_frasa"])==len(scene["frasa"])
        for (start,end),text in zip(scene["masa_frasa"],scene["frasa"]):
            result.append((offset+.20+start,offset+.20+end,text))
        offset+=scene["saat"]
    return sorted(result)


def extended_audio(assets, plan, out, original_duration):
    cut=plan["bingkai_potong"]/FPS
    inputs=["-i",str(assets/"audio-asal.m4a")]
    pieces=[f"[0:a]atrim=end={cut},asetpts=PTS-STARTPTS,afade=t=out:st={cut-.012}:d=0.012[first]"]
    order=["[first]"]
    for i,scene in enumerate(plan["babak"],1):
        inputs+=["-i",str(assets/f"suara-{i}.wav")]
        # Source voice files measure -18.6 to -19.2 LUFS. Match the original mix.
        gain=scene["gain_db"]
        length=scene["saat"]
        pieces.append(f"[{i}:a]aresample=48000,volume={gain}dB,alimiter=limit=0.89:level=0:latency=1,"
                      f"adelay=200,apad,atrim=duration={length}[voice{i}]")
        pieces.append(f"anoisesrc=a=0.002:r=48000:c=pink:s={71+i}:d={length},"
                      f"highpass=f=90,lowpass=f=1300,afade=t=in:d=0.08,afade=t=out:st={length-.1}:d=0.10[bed{i}]")
        pieces.append(f"[voice{i}][bed{i}]amix=inputs=2:duration=first:normalize=0[a{i}]")
        order.append(f"[a{i}]")
    pieces.append(f"[0:a]atrim=start={cut}:end={original_duration},asetpts=PTS-STARTPTS,afade=t=in:d=0.012[last]")
    pieces.append("".join(order)+"[last]"+f"concat=n={len(order)+1}:v=0:a=1[out]")
    subprocess.run(["ffmpeg","-v","error","-y","-threads","1",*inputs,"-filter_complex_threads","1",
                    "-filter_complex",";".join(pieces),"-map","[out]","-ar","48000","-ac","1","-c:a","aac","-b:a","128k",str(out)],check=True)


def assemble(episode):
    page, pilot, logo_file, page_name, ink, accent, place, issue, duration = PILOTS[episode]
    folder = HERE / page / pilot
    edit = folder / "production"
    picture = folder / "review" / "picture.mp4"
    audio = edit / "audio-preview.m4a"
    out = edit / (episode + "-preview.mp4")
    assets=edit/"sisipan"
    plan=json.loads((assets/"babak.json").read_text())
    base_duration=duration
    duration+=sum(scene["saat"] for scene in plan["babak"])
    if not 75<=duration<=90:
        raise ValueError(f"Pilot duration of {duration} s falls outside the requested 75–90 s")
    cards=extended_cards(assets,plan)
    if any(a>=b or a<0 or b>duration for a,b,_ in cards) or any(x[1]>y[0]+.001 for x,y in zip(cards,cards[1:])):
        raise ValueError("Subtitle timings overlap or exceed picture")
    logo = Image.open(HERE / page / "branding_v3" / logo_file).convert("RGBA")
    logo.thumbnail((28, 28), Image.Resampling.LANCZOS)
    mask = Image.new("L", logo.size)
    ImageDraw.Draw(mask).ellipse((0, 0, logo.width-1, logo.height-1), fill=255)
    font = ImageFont.truetype(str(FONT), 21)
    brand = ImageFont.truetype(str(FONT), 11)
    small = ImageFont.truetype(str(FONT), 12)
    @lru_cache(maxsize=9)
    def overlay(card, opening):
        im = Image.new("RGBA", (WIDTH, HEIGHT))
        draw = ImageDraw.Draw(im)
        if opening:
            # Keep the first line aligned with the logo. The location and issue
            # are dated context for the illustration, outside the dialogue.
            for y in range(140):
                alpha = round(180 * (1-y/140)**1.3)
                draw.line((0,y,WIDTH,y), fill=(12,20,24,alpha))
            im.paste(logo, (18, 27), mask)
            draw.text((52,28), page_name, font=small, fill="white", stroke_width=1, stroke_fill=(20,26,30,160))
            draw.text((52,45), "Ilustrasi 3D", font=brand, fill=accent, stroke_width=1, stroke_fill=ink)
            draw.text((18,67), place, font=small, fill="white", stroke_width=1, stroke_fill=(20,26,30,175))
            draw.text((18,83), issue, font=small, fill="white", stroke_width=1, stroke_fill=(20,26,30,175))
        if card:
            lines = balance(draw, card, font)
            for i,line in enumerate(lines):
                y = 486 - (len(lines)-1-i)*26
                assert draw.textlength(line,font=font) <=296, line
                draw.text((163,y+2),line,font=font,anchor="ms",fill=(9,17,21,205),
                          stroke_width=3,stroke_fill=(9,17,21,160))
                draw.text((163,y),line,font=font,anchor="ms",fill="#FFF8E9" if episode=="SME-01" else "#FFFCF2",
                          stroke_width=1,stroke_fill=(18,32,38,240))
        return im.tobytes()
    # Pilot clips have different colour metadata at shot boundaries. Decode to
    # one small, uniform frame stream before burning time-based subtitle cards.
    with tempfile.TemporaryDirectory(dir=edit) as tmp:
        frames = Path(tmp) / "picture.rgb"
        draft = Path(tmp) / "preview.mp4"
        draft_audio=Path(tmp)/"audio.m4a"
        extended_audio(assets,plan,draft_audio,base_duration)
        base=Path(tmp)/"base.rgb"
        subprocess.run(["ffmpeg","-loglevel","error","-threads","1","-i",str(picture),
                        "-vf",f"scale={WIDTH}:{HEIGHT},format=rgb24","-fps_mode","passthrough",
                        "-c:v","rawvideo","-threads","1","-f","rawvideo",str(base)],check=True)
        frame_bytes=WIDTH*HEIGHT*3
        if base.stat().st_size!=base_duration*FPS*frame_bytes:
            raise ValueError("Base scene duration has changed")
        with base.open("rb") as source, frames.open("wb") as target:
            for _ in range(plan["bingkai_potong"]):
                target.write(source.read(frame_bytes))
            for i,scene in enumerate(plan["babak"]):
                for rgb in insert_frames(folder,episode,i,scene["saat"],FPS):
                    target.write(rgb)
            shutil.copyfileobj(source,target)
        base.unlink()
        assert frames.stat().st_size == WIDTH * HEIGHT * 3 * FPS * duration
        command = ["ffmpeg","-hide_banner","-loglevel","error","-y",
               "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}",
               "-framerate",str(FPS),"-i",str(frames),
               "-f","rawvideo","-pixel_format","rgba","-video_size",f"{WIDTH}x{HEIGHT}","-framerate",str(FPS),
               "-i","pipe:0","-i",str(draft_audio),"-filter_complex_threads","1","-filter_complex",
               "[0:v][1:v]overlay=shortest=1,setsar=1[v]",
               "-map","[v]","-map","2:a","-c:v","libx264","-threads","2","-preset","veryfast",
               "-crf","19","-pix_fmt","yuv420p","-c:a","copy","-t",str(duration),"-movflags","+faststart",str(draft)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
            for frame in range(duration*FPS):
                t = (frame+.5)/FPS
                current = next((text for start,end,text in cards if start<=t<end), "")
                proc.stdin.write(overlay(current, t < 4.8))
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg failed for "+episode)
        # Check the encoded tracks before publishing the review files locally.
        info=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(draft)]))
        video=next(s for s in info["streams"] if s["codec_type"]=="video")
        sound=next(s for s in info["streams"] if s["codec_type"]=="audio")
        if int(video["nb_read_frames"])!=duration*FPS or any(abs(float(s["duration"])-duration)>.04 for s in (video,sound)) or float(video["duration"])<=60:
            raise ValueError("Export failed the Facebook Reel duration check")
        srt=Path(tmp)/"captions.srt"
        srt.write_text("".join(f"{i}\n{timestamp(a)} --> {timestamp(b)}\n{text}\n\n" for i,(a,b,text) in enumerate(cards,1)))
        draft_audio.replace(audio)
        srt.replace(edit/"sari-kata.srt")
        draft.replace(out)
    print(out)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", choices=PILOTS)
    assemble(parser.parse_args().episode)
