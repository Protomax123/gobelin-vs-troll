#!/usr/bin/env python3
"""Prépare une musique pour le jeu : silences coupés au début et à la fin, même niveau sonore pour tous les morceaux, fichier léger.
Usage : python3 outils/generer_musique.py fichier.mp3 nom        nom = accueil, combat ou monde1 à monde6
Résultat : ressources/musiques/<nom>.mp3. La boucle (fondu de la fin sur le début) est faite par le jeu."""
import json, subprocess, sys
from pathlib import Path
src, nom = sys.argv[1:3]; assert nom in ('accueil', 'combat', *(f'monde{k}' for k in range(1, 7))), nom
D = Path(__file__).resolve().parent.parent / 'ressources' / 'musiques'; D.mkdir(exist_ok=True); sortie = D / f'{nom}.mp3'
coupe = 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse'
ff = lambda *a: subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-y', '-i', src, '-vn', '-map_metadata', '-1', *a], capture_output=True, text=True)
N = 'loudnorm=I=-18:TP=-2:LRA=9'; r = ff('-af', f'{coupe},{N}:print_format=json', '-f', 'null', '-'); assert r.returncode == 0, r.stderr[-400:]
m = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
r = ff('-af', f"{coupe},{N}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true", '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '112k', str(sortie)); assert r.returncode == 0, r.stderr[-400:]
d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(sortie)], capture_output=True, text=True).stdout)
print(f"{nom} : {d:.0f} s, {sortie.stat().st_size // 1024} Ko, niveau d'origine {m['input_i']} LUFS")
