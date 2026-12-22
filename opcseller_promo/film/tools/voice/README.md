# 配音：重跑步骤

模型、参考音和合成出来的声音都不进仓库。下面的 `W` 是任意一个仓库外的工作目录。

1. **参考音**（约 9 秒）。用 Qwen3-TTS 的 VoiceDesign 模型（Apache-2.0）合成，不是任何真人的声音。
   - 声音描述：二十七八岁的女性，声音干净、松弛，带一点笑意，像用手机给朋友发语音，咬字不刻意，语调起伏明显，随意自然，不甜腻，不播音腔。
   - 台词：哎，我跟你说，这个我上周刚试过。一开始我也不太信，后来自己跑了一遍，嗯，还真挺省事的。
2. **整段合成**：CosyVoice 3（`FunAudioLLM/Fun-CosyVoice3-0.5B-2512`，Apache-2.0）。CPU 上约为音频时长的 5–9 倍。一次只跑一个，占内存约 7 GB。
   `COSYVOICE_REPO=… python synth.py --model … --cues cues.json --prompt W/ref.wav --prompt_text "上面那句台词" --mode zs --seed 11 --out W/full --tag _d2`
   一定要用 `zs`。`xl` 模式只取音色，不取语气，换哪个参考音念出来都一样。
3. **提速 6%**（不变调）：每个文件过一遍 `ffmpeg -af atempo=1.06`，存成 `W/fast/<段名>.wav`。
4. **切开**：`python passage.py script.json 语音识别模型目录 W/fast/ W/cut 响度参照.wav 0.42`（参照可以用任何一段正常音量的人声）。检查打印出来的 `match`，低于 90% 的段要听一下或重录。模型有时会在开口前带一声气声，再空半秒（第九稿的 `hb` 就是），这种要先把气声剪掉再切，否则片子的第一秒没有人说话。
5. **写回时间**：`python assemble.py ../.. W/cut '{"s4":0.35,"s8":0.2,"s9":0.6,"s10":0.6,"s12":1.2,"s1a":0.2,"s1b":0.3}'`，然后 `build.sh c`、`a`、`b`。
6. **铺到时间线**：`python place.py W/cut/place_c.json vo.wav`，再交给 `../mix.sh`。

改了旁白，`script.json`、`cues.json`、`../../beats.json`、`../../openings.json` 四处要一起改。
