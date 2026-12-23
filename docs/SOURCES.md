# Sources and distribution boundaries

[Home](../README.md) · [Optional modes](MODES.md)

## Included files

- **Code lineage.** This work builds on Leonard Loh's [Hand-Controller](https://github.com/leonardlohky/Hand-Controller/tree/ed5a26a204d6a02bf0ea2896c90c4aab9d787498). Windows control, overlays, keyboard modes and training tools have changed substantially. [LICENSE](../LICENSE) preserves the upstream MIT text and its 2021 leonardlohky copyright notice. Retain that notice with copies or substantial portions. No separate license grant for subsequent contributions, model files or artwork is asserted here.
- **Hand typing.** The active [model](../airtyping-model.json) and [comparison baseline](../air_v1/airtyping-model.json) identify their source as synthetic. They contain numerical parameters and training metadata. [train_airtyping.py](../train_airtyping.py) generates labeled motion trials and fits the current classifier. The baseline is used for comparisons. No personal calibration or webcam recording is part of these files.
- **Artwork.** The PNG and multi-size ICO depict the same AI-generated hand and N mark created for this project. No claim of trademark clearance, exclusivity or a separate artwork license is made.
- **Vocabulary.** Starter words appear in the source code. No external word corpus is supplied. Azerbaijani text in the program supports the optional localization, key labels and language tests.

## Separate dependencies

The installer resolves [requirements.txt](../requirements.txt) through pip. No Python distribution, dependency wheel, compiled library or MediaPipe model bundle is included. The dependency metadata reviewed for this build identifies [NumPy](https://pypi.org/project/numpy/1.26.4/) as BSD, [MediaPipe](https://pypi.org/project/mediapipe/0.10.21/) as Apache 2.0, [OpenCV contrib](https://pypi.org/project/opencv-contrib-python/4.11.0.86/) as Apache 2.0, [pynput](https://pypi.org/project/pynput/1.8.1/) as LGPLv3 and [ONNX Runtime](https://pypi.org/project/onnxruntime/1.23.2/) as MIT. These are package-level descriptions. Check the actual wheel notices, bundled codecs, models and transitive components before distributing a packaged application.

## External resources excluded from this tree

| Resource | Origin and boundary |
| --- | --- |
| Extended Azerbaijani frequency list | An earlier version used [LocalDoc Azerbaijani Words Frequency](https://huggingface.co/datasets/LocalDoc/azerbaijani_words_frequency/tree/b4bfe4808437cd341f15854a19e0e24d46152ed7), derived from [AzTC](https://huggingface.co/datasets/LocalDoc/AzTC). That version lowercased words, combined counts and filtered characters. The dataset card lists MIT. The reviewed revision offered no separate license file. The corpus and transformed list are omitted. |
| Extended English list | Earlier local experiments used Josh Kaufman's [Google 10000 English](https://github.com/first20hours/google-10000-english), derived from Google Web Trillion Word Corpus data via Peter Norvig. See the [use and licensing note](https://github.com/first20hours/google-10000-english/blob/master/LICENSE.md). No copy is included. |
| Visual speech | [Ma et al., Auto-AVSR, ICASSP 2023](https://github.com/mpc001/auto_avsr), LRS3 visual model, via the [quantized ONNX export by eschmechel](https://huggingface.co/eschmechel/auto-avsr-lrs3-vsr-int8-onnx). The model card limits these weights to research and non-commercial use. The code license does not grant unrestricted model use. The optional [download script](../setup_lips.py) fetches the model and tokens directly and checks their hashes. No weights, tokens, training clips or derived speech adapters are bundled. |
| GRID | Local experiments used [Cooke, Barker, Cunningham and Shao, The GRID Audio-Visual Speech Corpus](https://zenodo.org/records/3625687), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mouth regions were cropped, converted to grayscale and resized. Alignment pauses were removed. The corpus terms do not remove base-model restrictions. GRID files and adapter weights are excluded. |
| Other media and legacy OCR | No third-party video, audio, subtitle or extracted frame is supplied. Earlier experiments used PaddleOCR's Latin PP-OCRv5 recognizer and an [ONNX conversion](https://huggingface.co/OllmOne/PP-OCRv5/blob/7f1ea9170f68d4f88bf8cb457399dedc9b2acd11/latin_pp-ocrv5_mobile_rec.onnx). The historical notice identifies Apache 2.0. OCR is absent from this version. |

Check the provider's current terms before obtaining external resources. A file path or a download helper does not confer redistribution rights.
