# Cylinder Models：SasView 形式の円柱モデルを置く Blender アドオン

[English README](README.md)

小角散乱（SAXS／SANS）の解析で使う円柱系の形状モデルを、Blender に立体として置くアドオンです。[SasView](https://www.sasview.org/)／[sasmodels](https://github.com/SasView/sasmodels) でフィットして得たパラメータ（`radius`、`thickness`、`length` など。名前も意味も同じ）を入れると、その形が 3D オブジェクトになります。図を作るとき、フィットの結果が物理的に妥当かを見るとき、モデルを人に説明するときに使えます。

![全 8 モデルを Sweep = 270° で切り開いたところ](docs/listing/preview_models.png)

*全 8 モデルを Sweep = 270° で切り開いたところ。部分が 2 つ以上あるモデルには小さな Gap を入れています。*

- 対応は Blender 4.2 以降で、5.2.2 LTS で動作を確かめています。
- UI は英語と日本語に対応しています。Blender の言語設定（*プリファレンス > インターフェース > 翻訳*）に従って切り替わります。
- GNU GPL v3 以降で公開する自由ソフトウェアです。誰でも自由に使う、調べる、改変する、配布することができます。Issue や Pull Request を歓迎します（[CONTRIBUTING.md](CONTRIBUTING.md)）。

## インストール

1. `cylinder_models-<バージョン>.zip` を用意する（[リリースのページ](https://github.com/IndigoCarmine/Cylinders/releases)からダウンロードするか、下の手順で作る）。
2. Blender で *Edit > Preferences > Get Extensions* を開き、右上の ▾ から *Install from Disk…* を選んで zip を指定する。

ソースから zip を作るとき：

```
blender --command extension build --source-dir cylinder_models --output-dir dist
```

開発中は、`cylinder_models` フォルダを `extensions/user_default/` にリンクするかコピーしてもかまいません。

## 使い方

3D ビューポートで **Add (Shift+A) > Mesh > Cylinder Models** を開き、モデルを選びます。パラメータは左下の *Adjust Last Operation* パネル（F9）で変えられます。

| メニュー | SasView モデル | パラメータ | 作られる部分 |
|---|---|---|---|
| Cylinder | [`cylinder`](https://www.sasview.org/docs/user/models/cylinder.html) | radius, length | core |
| EllipticalCylinder | [`elliptical_cylinder`](https://www.sasview.org/docs/user/models/elliptical_cylinder.html) | radius_minor, axis_ratio, length | core（x 方向の半軸 = radius_minor、y 方向の半軸 = radius_minor·axis_ratio） |
| HollowCylinder | [`hollow_cylinder`](https://www.sasview.org/docs/user/models/hollow_cylinder.html) | radius（内側の半径）, thickness, length | shell（両端は開いている） |
| CoreShellCylinder | [`core_shell_cylinder`](https://www.sasview.org/docs/user/models/core_shell_cylinder.html) | radius, thickness, length | core, shell（シェルは両端面も覆う。全長 = length + 2·thickness） |
| CoreShellBicelle | [`core_shell_bicelle`](https://www.sasview.org/docs/user/models/core_shell_bicelle.html) | radius, thick_rim, thick_face, length | core、face（両端の円盤 2 枚。半径 = radius）、rim（高さ = length + 2·thick_face） |
| MultiCoreShellCylinder | [`core_multi_shell`](https://www.sasview.org/docs/user/models/core_multi_shell.html) の円柱版 | radius, length, 各層の thickness と face thickness, hollow_core | core, shell1 … shellN |
| CappedCylinder | [`capped_cylinder`](https://www.sasview.org/docs/user/models/capped_cylinder.html) | radius, radius_cap (≥ radius), length | core（球冠つき。radius_cap = radius なら球円柱） |
| StackedDisks | [`stacked_disks`](https://www.sasview.org/docs/user/models/stacked_disks.html) | thick_core, thick_layer, radius, n_stacking | core（円盤 n 枚）, layer（円盤 2n 枚） |

扱うのは形だけです。散乱長密度、多分散、配向、`stacked_disks` の `sigma_d` などは形に影響しないので、入力にはありません。

- 端面の厚みの既定値は、どのモデルでも 0 です。そのため MultiCoreShellCylinder は端が開いた多層チューブで、CoreShellBicelle は face のない状態で始まります。face を付けるには `thick_face` を入れてください。CoreShellCylinder は SasView と同じく、常に両端面を覆います。
- **Axis Ratio**（Hollow／CoreShell／Bicelle／MultiCoreShell）：断面を楕円にします。シェルの厚みは両方の半軸に同じだけ足します（SasView の [`core_shell_bicelle_elliptical`](https://www.sasview.org/docs/user/models/core_shell_bicelle_elliptical.html) と同じ定義）。

### MultiCoreShellCylinder の層

![シェルごとの厚みを入れる「最後の操作を調整」パネル](docs/listing/preview_ui_ja.png)

**Number of Shells** で層の数を決め、**Thickness** で厚みの入れ方を選びます。

- *Uniform*：すべての層に共通の Thickness／Face Thickness を入れます。Face Thickness = 0（既定値）だと端が開いた多層チューブになり、0 より大きくすると端面も覆うシェルになります。
- *Per Shell*：Number of Shells の数だけ、層ごとの入力欄（Thickness と Face）が並びます。層の数を増やすと、新しい層には一つ内側の層の値が入ります。減らしても外側の層の値は覚えているので、また増やすと元に戻ります。Uniform から切り替えると、Uniform の値から始まります。
- *Hollow Core*：コアを溶媒として扱い、コアのオブジェクトを作りません。

スクリプトから使う例（`name` キーは Blender の都合で必要です。値は何でもかまいません）：

```python
bpy.ops.mesh.cylmod_multi_core_shell_cylinder(
    radius=0.5, length=4.0, shell_mode='PER_SHELL',
    shells=[{"name": "", "thickness": 0.2, "face_thickness": 0.1},
            {"name": "", "thickness": 0.3, "face_thickness": 0.0}])
```

### Gap（層間のすき間）

部分が 2 つ以上あるモデル（CoreShell／Bicelle／MultiCoreShell／StackedDisks）には、表示用の **Gap** があります。隣り合う部分が接する面ごとに両側の部分を gap/2 ずつ引っ込めるので、境界面どうしが gap だけ離れます。いちばん外側の面は SasView の寸法のまま変わりません。すき間のぶん各部分の体積は少し小さくなるので、体積が大事なときは Gap を 0 にしてください。

gap で潰れてしまう部分はエラーにせず作りません。シェルの端面だけが潰れるときは、側面の筒を残します。何を作らなかったかはステータスバーに出ます。

### 共通オプション

- **Vertices**：円周方向の分割数。
- **Sweep**：360° より小さくすると、モデルを切り開いて内部の層を見せます。切断面はふさがれ、どの部分も閉じた立体のままです。
- **Unit Scale**：入力した長さ 1 あたりの Blender 単位。例：SasView の Å の値をそのまま入れて nm にするなら 0.1。
- **Output**：*Separate Objects*（部分ごとに別オブジェクトにして Empty の子にする）または *Single Mesh*（1 つのメッシュにまとめ、部分ごとにマテリアルスロットを分ける）。
- **Materials／Shell Alpha**：`Cyl_Core`, `Cyl_Shell1…`, `Cyl_Face`, `Cyl_Rim`, `Cyl_Layer` を作って割り当てます。Shell Alpha はコア以外の不透明度で、同じマテリアルを使うすべてのオブジェクトに効きます。
- モデル名と入力値は、Empty（オブジェクトが 1 つのときはそれ自体）のカスタムプロパティ `cylinder_model`、`cylinder_params` に記録されます。

## SasView／sasmodels について

[SasView](https://www.sasview.org/) は、小角散乱（SAXS・SANS）データを解析するオープンソースのソフトウェアです。「あらゆる小角散乱データの解析のために、オープンソースで共同開発されたソフトウェアを提供する」ことを目的に、散乱施設や大学の研究者が共同で開発しています（[About SasView](https://www.sasview.org/about/)、[GitHub のソース](https://github.com/SasView/sasview)）。

[sasmodels](https://github.com/SasView/sasmodels) は、SasView が使っている散乱モデルのライブラリです。多くの粒子形状の形状因子 P(Q) と構造因子 S(Q) が入っていて、Python のスクリプトからも使えます。各モデルの形とパラメータの定義は、[SasView のドキュメント](https://www.sasview.org/docs/index.html)のモデルのページに書かれています。上のモデル表から、それぞれのページへリンクしています。

このアドオンはそれらのページのパラメータ定義に従っているので、SasView のフィットで得た値をそのまま入れられます。描くのは形だけで、散乱の計算はしません。データのフィットには SasView や sasmodels そのものを使ってください。

### SasView の引用

SasView や sasmodels を研究に使ったときは、SasView プロジェクトの[引用のページ](https://www.sasview.org/cite/)の案内に従い、使ったバージョンを引用してください。そのページにある例：

- SasView：*P. Sharp et al. SasView Version 6.2.1, 10.5281/zenodo.23341941*。DOI はリリースごとに違います。SasView 6 以降では *Help > Cite SasView* からも引用の書き方を出せます。
- sasmodels：*S. Shrestha et al. Sasmodels Version 1.1.0, 10.5281/zenodo.20270238*。v1.0.12 以前は *P. Kienzle, et. al., SasModels vX.Y.Z, https://github.com/SasView/sasmodels*。

謝辞の文例も案内されています。

> This work benefited from the use of the SasView project, originally developed
> under NSF award DMR-0520547 and containing code developed with funding from the
> European Union's Horizon 2020 research and innovation programme under the
> SINE2020 project, grant agreement No 654000.

自分が使ったバージョンの書き方は [sasview.org/cite](https://www.sasview.org/cite/) で確かめてください。

**注記：** Cylinder Models は独立したプロジェクトで、SasView の一部ではなく、SasView プロジェクトとは関係がなく、公認も受けていません。SasView や sasmodels の名前は、どのモデルの定義に従っているかを示すためだけに使っています。

## テスト

```
blender --background --factory-startup --python tests/test_in_blender.py
blender --background --factory-startup --python tests/render_preview.py -- preview.png
```

`test_in_blender.py` は全モデルについて次のことを確かめ、失敗したら終了コード 1 で終わります。`render_preview.py` は全モデルを Workbench で手早く描き、目で確かめるのに使います。`docs/listing/` の画像は `tools/` のスクリプトで作ります（`docs/listing/LISTING.md` を参照）。

- どの部分も閉じた多様体で、法線が外向きである
- 体積が解析解と合う
- Sweep、Gap（潰れた部分を作らないことを含む）、Unit Scale、Single Mesh、Per Shell、エラー処理が正しく動く
- UI のすべての文字列に日本語訳がある

## ファイル構成

- `cylinder_models/geometry.py`：bpy に依存しない純 Python の形状生成。どの部分も、プロファイルを z 軸のまわりに回して作る
- `cylinder_models/operators.py`：オペレーター、マテリアル、メニュー
- `cylinder_models/translations.py`：UI の日本語訳
- `cylinder_models/__init__.py`, `cylinder_models/blender_manifest.toml`：登録と extension のメタデータ
- `tests/`：テストとプレビューの描画
- `tools/`、`docs/listing/`：extensions.blender.org の掲載用画像と、それを作るスクリプト

## ライセンス

Copyright © 2026 Yuhei Yamada.

GNU General Public License v3.0 以降です。[LICENSE](LICENSE) を見てください。
