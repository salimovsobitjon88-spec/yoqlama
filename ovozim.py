"""vcK.wav nutqini namuna.wav egasining ovoz tusiga o'tkazadi -> vcnK.wav"""
import sys, soundfile as sf
from chatterbox.vc import ChatterboxVC
m = ChatterboxVC.from_pretrained('cpu'); m.set_target_voice(sys.argv[1])
for k in range(int(sys.argv[2])):
    sf.write(f'vcn{k}.wav', m.generate(f'vc{k}.wav').squeeze().numpy(), m.sr); print('ovoz', k + 1, '/', sys.argv[2], flush=True)
