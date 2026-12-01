#!/usr/bin/env python3
"""Extract the character SVG from teammate_character_studio.html and turn it
into a token-ized render template (no JS, no UI, no bubble, no drag handles).
Tokens are replaced per-frame by rig.py.  Output: /tmp/work/puppet_base.svg
Also writes /tmp/work/armL_tpl.txt and armR_tpl.txt (dynamic arm blocks).
"""
import re

SRC = "/home/z/my-project/upload/teammate_character_studio.html"
OUT = "/tmp/work/puppet_base.svg"

html = open(SRC).read()
m = re.search(r'<svg id="characterSvg".*?</svg>', html, re.S)
svg = m.group(0)

svg = re.sub(r'<style>.*?</style>', '', svg, flags=re.S)
svg = re.sub(r'<g id="dragHandlesGroup">.*?</g>', '', svg, flags=re.S)
svg = re.sub(r'<rect id="exportBgRect"[^/]*/>', '', svg, flags=re.S)
svg = re.sub(r'<g id="speechBubbleGroup">.*?</g>', '', svg, flags=re.S)

# --- root svg tag: token viewBox/size ---
svg = svg.replace('viewBox="0 0 600 720" width="600" height="720"',
                  'viewBox="{VB}" width="{OW}" height="{OH}"')

# --- outfit toggles ---
svg = svg.replace('<g id="outfitJacket">', '<g id="outfitJacket" display="{OF_J}">')
svg = svg.replace('<g id="outfitShirt" display="none">', '<g id="outfitShirt" display="{OF_S}">')
svg = svg.replace('<g class="arm-outfit-jacket">', '<g class="arm-outfit-jacket" display="{OF_J}">')
svg = svg.replace('<g class="arm-outfit-shirt" display="none">', '<g class="arm-outfit-shirt" display="{OF_S}">')
assert svg.count('{OF_J}') == 5, svg.count('{OF_J}')

# --- eyes ---
svg = svg.replace('<g id="eyesNormal">', '<g id="eyesNormal" display="{EYE_NORMAL}">')
svg = svg.replace('<g id="eyesHappy" display="none">', '<g id="eyesHappy" display="{EYE_HAPPY}">')
svg = svg.replace('<g id="eyesSquint" display="none">', '<g id="eyesSquint" display="{EYE_SQUINT}">')
svg = svg.replace('<g id="eyesWink" display="none">', '<g id="eyesWink" display="{EYE_WINK}">')
svg = svg.replace('<g id="pupilL">', '<g id="pupilL" transform="{PUP_T}">')
svg = svg.replace('<g id="pupilR">', '<g id="pupilR" transform="{PUP_T}">')
svg = svg.replace('<ellipse id="blinkL" cx="264" cy="224" rx="17" ry="0"',
                  '<ellipse id="blinkL" cx="264" cy="224" rx="17" ry="{BL_RY}"')
svg = svg.replace('<ellipse id="blinkR" cx="336" cy="224" rx="17" ry="0"',
                  '<ellipse id="blinkR" cx="336" cy="224" rx="17" ry="{BL_RY}"')

# --- brows / head / body transforms ---
svg = svg.replace('<path id="browL" d=', '<path id="browL" transform="{BROWL_T}" d=')
svg = svg.replace('<path id="browR" d=', '<path id="browR" transform="{BROWR_T}" d=')
svg = svg.replace('<g id="headAssembly" transform="translate(300,350)">',
                  '<g id="headAssembly" transform="{HEAD_T}">')
svg = svg.replace('<g id="upperBodyGroup" transform="translate(300,505)">',
                  '<g id="upperBodyGroup" transform="{UP_T}">')
svg = svg.replace('<ellipse id="groundShadow" cx="300" cy="672" rx="86" ry="13" fill="#000" fill-opacity=".2"/>',
                  '<ellipse id="groundShadow" cx="300" cy="672" rx="{SH_RX}" ry="13" fill="#000" fill-opacity="{SH_OP}"/>')
svg = svg.replace('<g id="moustacheGroup" transform="translate(300,269)">',
                  '<g id="moustacheGroup" transform="{MOUST_T}">')

# --- mouth variants ---
for mid in ["smile","bigSmile","openA","openO","openE","closedM","hmm","wavy","smirk"]:
    svg = svg.replace(f'<g id="mouth-{mid}">', f'<g id="mouth-{mid}" display="{{M_{mid}}}">')
    svg = svg.replace(f'<g id="mouth-{mid}" display="none">', f'<g id="mouth-{mid}" display="{{M_{mid}}}">')

# --- fx groups ---
FXD = {"eureka": 'transform="translate(300,42)"', "nervous": 'transform="translate(388,162)"',
       "thinking": 'transform="translate(394,116)"', "celebrate": '',
       "facepalm": 'transform="translate(210,126)"', "shocked": None}
for k, tr in FXD.items():
    if tr:
        old = f'<g id="fx-{k}" display="none" {tr}>'
    else:  # shocked carries stroke attrs instead of a transform
        old = re.search(r'<g id="fx-%s" display="none"[^>]*>' % k, svg).group(0)
    new = f'<g id="fx-{k}" display="{{FX_{k.upper()}}}" {{FXT_{k.upper()}}}>'
    assert old in svg, (k, old)
    svg = svg.replace(old, new)

# --- arms: cut static blocks, convert to dynamic templates --------------------
m2 = re.search(r'<g id="armL"[^>]*>.*?(?=<g id="fxGroup">)', svg, re.S)
block = m2.group(0)
m_armL = re.search(r'<g id="armL"[^>]*>.*?</g>\s*</g>\s*</g>', block, re.S)
armL_xml = m_armL.group(0)
rest = block[m_armL.end():]
m_armR = re.search(r'<g id="armR"[^>]*>', rest)
armR_xml = rest[m_armR.start():].rstrip()


def arm_template(xml, side):
    L = side == "L"
    x = 240 if L else 360
    wrist = ' scale(-1,1)' if L else ''
    inner = re.sub(r'^<g id="arm%s"[^>]*>' % side, '', xml)
    inner = re.sub(r'</g>\s*$', '', inner)
    hand_id = "handL" if L else "handR"
    inner = re.sub(r'<g id="%s"[^>]*>' % hand_id,
                   f'<g id="{hand_id}" transform="translate(0,64) rotate({{WR_{side}}}){wrist}">', inner)
    inner = inner.replace('<g id="forearm%s" transform="translate(0,68) rotate(10)">' % side,
                          f'<g id="forearm{side}" transform="translate(0,68) rotate({{EL_{side}}})">')
    inner = re.sub(r'<g class="arm-outfit-jacket"[^>]*>',
                   '<g class="arm-outfit-jacket" display="{OF_J}">', inner)
    inner = re.sub(r'<g class="arm-outfit-shirt"[^>]*>',
                   '<g class="arm-outfit-shirt" display="{OF_S}">', inner)
    if not L:
        inner = inner.replace('<g id="handRShape"></g>', '<g id="handRShape">{HAND_R}</g>')
        inner = inner.replace('<g id="propSlotR"></g>', '<g id="propSlotR">{PROP}</g>')
    return '<g id="arm%s" transform="translate(%d,386) rotate({SH_%s})">%s</g>' % (side, x, side, inner)


armL_tpl = arm_template(armL_xml, "L")
armL_tpl = armL_tpl.replace(' scale(-1,1)"></g>', ' scale(-1,1)">{HAND_L}</g>')
assert '{HAND_L}' in armL_tpl, armL_tpl[-500:]
assert '{HAND_R}' in arm_template(armR_xml, "R")
armR_tpl = arm_template(armR_xml, "R")

svg = svg.replace(block, '\n')
svg = svg.replace('<g id="armsMidSlot"></g>', '<g id="armsMidSlot">{ARMS_MID}</g>')
svg = svg.replace('<g id="armsFrontSlot"></g>', '<g id="armsFrontSlot">{ARMS_FRONT}</g>')

open(OUT, "w").write(svg)
open("/tmp/work/armL_tpl.txt", "w").write(armL_tpl)
open("/tmp/work/armR_tpl.txt", "w").write(armR_tpl)
print("tokens:", sorted(set(re.findall(r'{[A-Z_0-9]+}', svg))))
print("armL tokens:", sorted(set(re.findall(r'{[A-Z_0-9]+}', armL_tpl))))
print("armR tokens:", sorted(set(re.findall(r'{[A-Z_0-9]+}', armR_tpl))))
print("base svg bytes:", len(svg))
