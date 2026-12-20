# SPDX-License-Identifier: GPL-3.0-or-later
"""UI translations.  English is the source language; Japanese is provided here.

Strings that Blender already translates (Radius, Thickness, Location, ...) are
left to Blender.  Operator labels and the strings drawn or reported by the
add-on itself use the context ``CONTEXT`` so that they cannot collide with
Blender's own messages.
"""

import bpy

CONTEXT = "CylinderModels"

JA = {
    # Menu and operator labels (model names are kept for SasView users)
    "Cylinder Models": "円柱モデル（Cylinder Models）",
    "Cylinder": "Cylinder（円柱）",
    "EllipticalCylinder": "EllipticalCylinder（楕円柱）",
    "HollowCylinder": "HollowCylinder（中空円柱）",
    "CoreShellCylinder": "CoreShellCylinder（コアシェル円柱）",
    "CoreShellBicelle": "CoreShellBicelle（コアシェル・バイセル）",
    "MultiCoreShellCylinder": "MultiCoreShellCylinder（多層コアシェル円柱）",
    "CappedCylinder": "CappedCylinder（球冠付き円柱）",
    "StackedDisks": "StackedDisks（積層ディスク）",

    # Operator descriptions
    "Add a solid cylinder (SasView: cylinder)":
        "中実の円柱を追加する（SasView: cylinder）",
    "Add an elliptical cylinder (SasView: elliptical_cylinder)":
        "断面が楕円の円柱を追加する（SasView: elliptical_cylinder）",
    "Add a hollow cylinder with open ends (SasView: hollow_cylinder)":
        "両端が開いた中空円柱を追加する（SasView: hollow_cylinder）",
    "Add a core-shell cylinder whose shell also covers the ends "
    "(SasView: core_shell_cylinder)":
        "シェルが両端面も覆うコアシェル円柱を追加する（SasView: core_shell_cylinder）",
    "Add a bicelle: core, face layers and a rim (SasView: core_shell_bicelle)":
        "コア・両端面の層・リムからなるバイセルを追加する（SasView: core_shell_bicelle）",
    "Add a cylinder with several concentric shells":
        "同心の多層シェルをもつ円柱を追加する",
    "Add a cylinder with spherical end caps (SasView: capped_cylinder)":
        "両端に球冠がついた円柱を追加する（SasView: capped_cylinder）",
    "Add a stack of core/layer disks (SasView: stacked_disks)":
        "コアと層からなる円盤を積み重ねたものを追加する（SasView: stacked_disks）",

    # Common options
    "Number of vertices around the circumference": "円周方向の頂点数",
    "Sweep": "掃引角",
    "Angle swept around the axis; less than 360° cuts the model open to show "
    "the inner layers":
        "軸のまわりに回す角度。360° より小さくすると、モデルを切り開いて内側の層を見せる",
    "Blender units per input length unit (e.g. 0.1 to enter SasView values in "
    "Å and get nm)":
        "入力した長さ 1 あたりの Blender 単位（例：SasView の Å の値を入れて nm にするなら 0.1）",
    "Separate Objects": "別々のオブジェクト",
    "One object per layer, parented to an empty":
        "層ごとに別のオブジェクトにして、Empty の子にする",
    "Single Mesh": "1 つのメッシュ",
    "One mesh; layers are told apart by material slots":
        "1 つのメッシュにまとめ、層はマテリアルスロットで区別する",
    "Assign a material per layer (Cyl_Core, Cyl_Shell1, ...)":
        "層ごとにマテリアルを割り当てる（Cyl_Core、Cyl_Shell1 など）",
    "Shell Alpha": "シェルの不透明度",
    "Opacity of the materials of all parts except the core":
        "コア以外のすべての部分のマテリアルの不透明度",
    "Display only: pull neighbouring layers apart by this distance at every "
    "interface (each side moves by gap/2); the outer surface keeps the SasView "
    "dimensions. Layers thinner than the gap are left out":
        "表示用：隣り合う層が接する面ごとに、この距離だけ層を離す（両側が gap/2 ずつ動く）。"
        "いちばん外側の面は SasView の寸法のまま。gap より薄い層は作らない",
    "Ratio of the major (y) to the minor (x) semi-axis of the core "
    "cross-section; shells add the same thickness to both axes":
        "コアの断面の、長い方の半軸（y）と短い方の半軸（x）の比。シェルの厚みは両方の半軸に同じだけ足す",

    # Model parameters
    "Cylinder radius": "円柱の半径",
    "Cylinder length": "円柱の長さ",
    "Radius Minor": "短半径",
    "Minor semi-axis (x)": "短い方の半軸（x 方向）",
    "Axis Ratio": "軸比",
    "Major semi-axis (y) / minor semi-axis": "長い方の半軸（y 方向）÷ 短い方の半軸",
    "Core (inner) radius": "コア（内側）の半径",
    "Wall thickness": "壁の厚み",
    "Core radius": "コアの半径",
    "Shell thickness, on the side and on both ends": "シェルの厚み（側面と両端面）",
    "Core length (total length = length + 2 × thickness)":
        "コアの長さ（全長 = length + 2 × thickness）",
    "Thick Rim": "リムの厚み",
    "Rim thickness (0: no rim)": "リムの厚み（0 ならリムを作らない）",
    "Thick Face": "端面の厚み",
    "Face thickness on each end (0: no faces)": "各端面の層の厚み（0 なら端面を作らない）",
    "Core length (total length = length + 2 × thick_face)":
        "コアの長さ（全長 = length + 2 × thick_face）",
    "Core length": "コアの長さ",
    "Hollow Core": "中空のコア",
    "The core is solvent: do not create it": "コアを溶媒として扱い、作らない",
    "Number of Shells": "シェルの数",
    "Number of shells around the core": "コアのまわりのシェルの数",
    "All shells have the same thicknesses": "すべてのシェルを同じ厚みにする",
    "Per Shell": "シェルごと",
    "Set the thicknesses of each shell": "シェルごとに厚みを設定する",
    "Radial thickness of every shell": "すべてのシェルの径方向の厚み",
    "Face Thickness": "端面の厚み",
    "Thickness of every shell on the ends (0: open-ended tubes)":
        "すべてのシェルの端面の厚み（0 なら端が開いた筒）",
    "Shells": "シェル",
    "Thicknesses of each shell, from the inside out; one entry per shell":
        "各シェルの厚み。内側から順に、シェル 1 つにつき 1 項目",
    "Radial thickness of this shell": "このシェルの径方向の厚み",
    "Thickness of this shell on each end (0: open ends)":
        "このシェルの各端面の厚み（0 なら端が開く）",
    "Radius Cap": "球冠の半径",
    "Radius of the spherical caps (>= radius; equal to radius gives a "
    "spherocylinder)":
        "両端の球冠の半径（radius 以上。radius と同じなら球円柱になる）",
    "Length of the cylindrical part": "円柱部分の長さ",
    "Thick Core": "コアの厚み",
    "Core thickness of each disk": "各円盤のコアの厚み",
    "Thick Layer": "層の厚み",
    "Layer thickness on each face of a disk": "円盤の各面につく層の厚み",
    "Disk radius": "円盤の半径",
    "N Stacking": "積層数",
    "Number of disks in the stack": "積み重ねる円盤の数",

    # Drawn by the add-on (context CONTEXT)
    "Shell": "シェル",
    "Thickness": "厚み",
    "Outer radius: {}": "外側の半径：{}",

    # Reports (context CONTEXT)
    "Gap: left out {}": "Gap のため作らなかった部分：{}",
    ", ": "、",
    "core": "コア",
    "shell": "シェル",
    "shell{n}": "シェル{n}",
    "faces of shell": "シェルの端面",
    "faces of shell{n}": "シェル{n}の端面",
    "face": "端面",
    "rim": "リム",
    "{n} core disk(s)": "コアの円盤 {n} 枚",
    "{n} layer disk(s)": "層の円盤 {n} 枚",
    "gap is too large: nothing would be left": "gap が大きすぎて、何も残りません",
    "radius_cap must be >= radius": "radius_cap は radius 以上にしてください",
}

_CONTEXTS = ("*", "Operator", CONTEXT)


def _dictionary():
    ja = {}
    for msgid, msgstr in JA.items():
        for ctx in _CONTEXTS:
            ja[(ctx, msgid)] = msgstr
    return {"ja_JP": ja}


def iface(msgid):
    return bpy.app.translations.pgettext_iface(msgid, CONTEXT)


def rpt(msgid):
    return bpy.app.translations.pgettext_rpt(msgid, CONTEXT)


def register(package):
    bpy.app.translations.register(package, _dictionary())


def unregister(package):
    bpy.app.translations.unregister(package)
