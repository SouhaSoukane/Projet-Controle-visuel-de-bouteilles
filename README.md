# GenAI Quality Lab

**Master 2 · IA générative · Inspection visuelle de bouteilles industrielles**

Ce projet étudie une question expérimentale et propose une application de contrôle qualité. **L’ajout d’images synthétiques améliore-t-il la détection des défauts sur des images réelles inédites ?**

Sur les 42 images du test interne, les neuf configurations ont produit les mêmes décisions. Avec les seules références réelles, le détecteur a correctement classé **36 images sur 42**, pour un **F1-score de 0,90**. L’ajout de références générées par VAE ou DDPM n’a corrigé aucune des six erreurs. Cette conclusion concerne le protocole et la catégorie étudiés.

L’application Gradio permet de soumettre une image, d’examiner les cinq références les plus proches, de consulter une interprétation, de simuler une décision humaine et de télécharger les rapports PDF et JSON.

## Sommaire

- [Organisation du projet](#organisation-du-projet)  
- [Préparer les données et le détecteur](#préparer-les-données-et-le-détecteur)  
- [Lancer dans Google Colab](#lancer-dans-google-colab)  
- [Lancer en local](#lancer-en-local)  
- [Activer Qwen](#activer-qwen)  
- [Tester une inspection](#tester-une-inspection)  
- [Architecture et choix techniques](#architecture-et-choix-techniques)  
- [Reproduire les expériences](#reproduire-les-expériences)  
- [Résultats et limites](#résultats-et-limites)  
- [Tests et dépannage](#tests-et-dépannage)  
- [Sources, licences et usage de l’IA](#sources-licences-et-usage-de-lia)

Le mode rapide fonctionne sur CPU sans clé d’API. Les poids du VAE et du DDPM servent aux expériences de génération. L’application finale utilise les 167 références réelles.

## Organisation du projet

Les chemins sont relatifs à la racine `GenAI_Quality_Lab/`. Les répertoires de données et de résultats peuvent être absents d’un dépôt léger.

| Chemin | Contenu |
| :---- | :---- |
| `notebooks/` | Notebook expérimental complété et notebook de lancement Gradio |
| `src/quality_assistant/` | Modules de détection, rédaction, vérification, validation et export |
| `src/quality_assistant/configurations/` | `assistant_config.json`, `verification_patterns.json`, `pdf_config.json` |
| `app/app.py` | Application Gradio installée par le notebook V3 |
| `tests/` | Scripts de vérification indépendants |
| `data/bottle/` | Images réelles et masques à télécharger séparément |
| `results/models/final_detector/` | Détecteur exporté et index des références |
| `results/models/llm/` | Modèle GGUF facultatif |
| `results/assistant/` | Mesures, rapports et simulations |
| `results/synthetic_anomalies/` | Expériences complémentaires sur les anomalies artificielles |
| `report/` | Rapport technique et documents associés |
| `requirements.txt`, `requirements-llm.txt` | Dépendances principales et facultatives |
| `environment.json` | Versions et plateforme relevées dans l’environnement de développement |

## Préparer les données et le détecteur

### 1\. Télécharger les images

Télécharger la catégorie **Bottle** depuis [MVTec AD](https://www.mvtec.com/research-teaching/datasets/mvtec-ad). Extraire les fichiers en conservant les sous-répertoires et les noms d’origine.

```
data/bottle/
├── train/good/
├── test/
│   ├── good/
│   ├── broken_large/
│   ├── broken_small/
│   └── contamination/
└── ground_truth/
    ├── broken_large/
    ├── broken_small/
    └── contamination/
```

Éviter un niveau supplémentaire tel que `data/bottle/bottle/`. Les fichiers de plusieurs catégories peuvent porter le même nom. Utiliser leur chemin relatif complet pour les identifier.

### 2\. Restaurer les ressources du détecteur

Copier l’export produit par le notebook principal dans `results/models/final_detector/` ou le reconstruire à partir des données. Le notebook Gradio suppose que les ressources existent déjà.

| Fichier | Fonction |
| :---- | :---- |
| `resnet18_extractor.pt` | Extracteur TorchScript utilisé à l’inférence |
| `resnet18_weights.pth` | Poids sauvegardés séparément, contrôlés lors de l’inventaire |
| `knn_detector.joblib` | Index scikit-learn ajusté sur les références |
| `reference_features.npy` | Matrice de 167 lignes et 512 colonnes |
| `reference_paths.csv` | Correspondance ordonnée entre identifiants, chemins et catégories |
| `detector_config.json` | Prétraitement, seuil, classes et paramètres du détecteur |

Pour reconstruire cet export, ouvrir la version **complétée** du notebook principal, identifiée dans l’environnement de travail sous le nom `03_Starter_Notebook (2).ipynb`. Exécuter les cellules de préparation des partitions, d’extraction ResNet18, de construction du k-NN sur les seules références réelles, de sélection du seuil sur validation et d’export du détecteur final. Le notebook initial distribué avec le sujet ne contient pas la solution entraînée.

**Conserver ensemble les fichiers d’un même export.** La ligne d’indice `i` du CSV doit correspondre au vecteur d’indice `i` du k-NN. Ne pas trier le CSV indépendamment de la matrice. Si les partitions d’origine sont indisponibles, documenter la nouvelle répartition et recalculer les résultats avant toute comparaison.

### 3\. Contrôler les chemins

Depuis la racine du projet, exécuter ce bloc dans Python ou dans une cellule Colab placée à la racine.

```py
from pathlib import Path
import pandas as pd

root = Path.cwd()
folder = root / "results/models/final_detector"
refs = pd.read_csv(folder / "reference_paths.csv")
assert len(refs) == 167 and refs["path"].is_unique
assert refs["reference_id"].tolist() == list(range(167))
assert refs["category"].eq("good").all()
missing = [p for p in refs["path"] if not (root / p).is_file()]
assert not missing, missing[:5]
print("167 références conformes accessibles")
```

## Lancer dans Google Colab

1. Placer le projet dans `Mon Drive/GenAI_Quality_Lab/`. Le notebook attend `/content/drive/MyDrive/GenAI_Quality_Lab/`.  
2. Ouvrir `Etape_7_Gradio_V3.ipynb` dans Colab avec un environnement CPU.  
3. Exécuter la première cellule de code pour monter Drive et vérifier les neuf modules. Elle installe uniquement certaines bibliothèques absentes. Si nécessaire, compléter l’environnement avec les dépendances principales.  
4. Exécuter la deuxième cellule pour écrire `app/app.py`. Elle conserve une copie du script précédent si le contenu diffère.  
5. Exécuter la troisième cellule pour démarrer Gradio. Ouvrir le lien proposé par Colab et garder la session active.

La dernière cellule facultative récupère le PDF et le JSON de la simulation la plus récente dans une archive ZIP. Vérifier l’identifiant affiché lorsque plusieurs personnes utilisent le même Drive.

Pour utiliser un autre emplacement, adapter la variable `root` dans le notebook. Les modules déduisent la racine du projet depuis `src/quality_assistant/config.py`.

## Lancer en local

Les commandes suivantes supposent un terminal ouvert à la racine du projet. La session de référence utilisait Python **3.13.18** sous Linux. Les scripts ont été exécutés dans des processus indépendants sur Colab. Une installation entièrement neuve sur un autre système reste à vérifier.

### Linux avec Bash

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -m pip check
python app/app.py
```

### Windows avec PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe app/app.py
```

&nbsp;

Ouvrir l’adresse locale affichée dans le terminal. Arrêter le serveur avec `Ctrl+C`. Si `app/app.py` manque, exécuter la cellule de création du script dans le notebook V3.

Les versions épinglées proviennent du relevé Colab. En cas d’indisponibilité d’un paquet pour la plateforme choisie, consulter [les distributions PyTorch](https://pytorch.org/get-started/locally/) et le fichier `environment.json`. Vérifier à nouveau les scores après tout changement de version. L’index Joblib a été produit avec **scikit-learn 1.6.1**.

## Activer Qwen

L’option générative utilise [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) en quantification Q4\_K\_M. Le fichier mesure environ 1,117 Go. Prévoir de l’espace pour la copie de travail locale.

### Installer le moteur CPU

Dans Colab, exécuter la cellule d’installation CPU avant de relancer le serveur. Dans un terminal Linux, utiliser les commandes ci-dessous avec un compilateur C/C++ et CMake disponibles.

```sh
export CMAKE_ARGS="-DGGML_CUDA=OFF -DGGML_NATIVE=ON"
export CMAKE_BUILD_PARALLEL_LEVEL=2
python -m pip install --no-cache-dir -r requirements-llm.txt
python -c "from llama_cpp import Llama; print('Import réussi')"
```

### Télécharger le modèle une seule fois

Exécuter depuis la racine du projet si le fichier GGUF est absent.

```py
from pathlib import Path
from huggingface_hub import hf_hub_download

folder = Path("results/models/llm")
folder.mkdir(parents=True, exist_ok=True)
hf_hub_download(
    repo_id="Qwen/Qwen2.5-1.5B-Instruct-GGUF",
    filename="qwen2.5-1.5b-instruct-q4_k_m.gguf",
    local_dir=folder,
)
```

Redémarrer l’interface pour afficher le choix **Génératif · Qwen**. Le modèle est chargé à la première demande. Si son initialisation échoue, l’interface signale le passage au mode rapide. Si Qwen produit un texte rejeté, le rapport conserve la réponse originale, les contrôles échoués et le texte de secours.

| Paramètre | Valeur |
| :---- | :---- |
| Prompt | V3, deux exemples fictifs |
| Contexte et lot | 4 096 et 256 tokens |
| CPU | 2 threads, aucune couche GPU |
| Génération | 80 tokens au maximum, température 0, graine 42 |
| Pénalité de répétition | 1,1 |

## Tester une inspection

1. Importer une image et sélectionner **Rapide**.  
2. Cliquer sur **Analyser la bouteille**. Examiner le score, le seuil, les cinq voisins et les recommandations.  
3. Saisir un identifiant fictif tel que `OP_TEST_001`. Choisir la décision simulée. Justifier toute correction.  
4. Cliquer sur **Valider la simulation et créer les rapports**, puis télécharger les deux fichiers.

| Image à importer | Score de référence | Décision automatique | Intérêt du cas |
| :---- | ----: | :---- | :---- |
| `data/bottle/train/good/067.png` | 3,638953 | Conforme | Vérifier le fonctionnement sur une image issue du dossier d’apprentissage |
| `data/bottle/test/contamination/015.png` | 9,444368 | Défectueux | Examiner une alerte et les références associées |
| `data/bottle/test/broken_small/007.png` | 4,286732 | Conforme | Rejouer un faux négatif et simuler une correction justifiée |

Pour le troisième cas, choisir **Défectueux** et indiquer que la correction est simulée à partir de l’annotation `broken_small`. La décision automatique doit rester visible. Les trois exemples servent à la démonstration. Les métriques scientifiques reposent sur les 42 images du test interne.

### Retrouver les fichiers

- Les JSON provisoire et simulé sont conservés dans `results/assistant/application/demonstrations/<rapport_id>/` après validation.  
- Les PDF simulés se trouvent dans `results/assistant/reports/pdf/simulations/`.  
- Les mesures et journaux sont regroupés sous `results/assistant/metrics/`.

L’identifiant opérateur est déclaré par l’utilisateur. Le prototype ne vérifie pas son identité. Éviter les données personnelles dans les commentaires.

## Architecture et choix techniques

```mermaid
flowchart TD
    A[Image soumise dans Gradio] --> B[ResNet18 puis k-NN]
    B --> C[Score et cinq voisins]
    C --> D[Règles métier]
    D -->|Rapide| E[Texte déterministe]
    D -->|Génératif| F[Qwen puis vérificateur]
    F -->|Rejet| E
    F -->|Acceptation| G[Rapport provisoire]
    E --> G
    G --> H[Validation simulée]
    H --> I[PDF et JSON]
```

&nbsp;

- **Détection** — `detector.py` convertit l’image en RGB, la redimensionne en 224 × 224 avec interpolation bilinéaire et applique la normalisation ImageNet. ResNet18 fournit un vecteur de 512 caractéristiques. Le score est la moyenne des distances euclidiennes aux cinq références conformes les plus proches.  
- **Décision** — À partir de **5,1258111000061035**, égalité comprise, le système classe le produit comme défectueux. Le seuil a été choisi sur la validation. Le score mesure une distance. Il ne représente pas une probabilité.  
- **Rédaction** — `quality_rules.py` vérifie les résultats numériques. `llm_runtime.py`, `llm_generator.py` et `llm_verifier.py` gèrent la rédaction facultative et ses 16 contrôles. Le choix du mode ne modifie ni le score ni le seuil.  
- **Traçabilité** — `report_builder.py`, `human_validation.py` et `pdf_generator.py` séparent la décision initiale, l’intervention simulée et l’export. `config.py` restaure les paramètres et les chemins.

Cette séparation permet de tester les règles sans charger les modèles et d’utiliser le mode rapide même lorsque Qwen est indisponible.

## Reproduire les expériences

### Partition interne de MVTec AD Bottle

| Ensemble | Conformes | Défectueuses | Total | Utilisation |
| :---- | ----: | ----: | ----: | :---- |
| Entraînement | 167 | 0 | 167 | Génération et références réelles |
| Validation | 52 | 31 | 83 | Sélection des paramètres et du seuil |
| Test final | 10 | 32 | 42 | Comparaison des neuf configurations |

Cette partition interne diffère du découpage officiel de MVTec AD. Les chemins d’origine restent inchangés. Pour reproduire la comparaison, réutiliser les listes d’images de chaque ensemble et conserver leur ordre. Le dossier physique `test/` contient aussi des images affectées à la validation interne.

### Ordre des expériences

1. Fixer les partitions avant toute génération. Contrôler l’absence de chemins communs entre les ensembles. Conserver les annotations du test hors de l’apprentissage et du réglage des paramètres.  
2. Entraîner le VAE sur les images conformes en 256 × 256\. Le modèle retenu utilise un espace latent de dimension 128, une perte de reconstruction avec régularisation KL, Adam, un taux d’apprentissage de 0,0001 et des lots de 16\. Le meilleur modèle a été obtenu à l’époque 99\.  
3. Entraîner le DDPM en 64 × 64 avec un U-Net d’environ 3,56 millions de paramètres, 500 étapes de diffusion et 50 époques. Comparer également les échantillonnages DDIM à 500, 250 et 100 étapes.  
4. Générer 50 images par graine pour chaque famille avec les graines **42, 123 et 2026**. Pour le VAE, les paramètres d’échantillonnage latent sont estimés sur les données d’apprentissage. Examiner des exemples réussis et des échecs.  
5. Comparer les images à résolution commune. Étudier leur diversité et leurs plus proches voisins réels. L’expérience complémentaire sur 270 anomalies artificielles utilise des masques procéduraux et trois intensités. Ces anomalies sont étudiées séparément des références conformes.  
6. Évaluer les références réelles seules, puis leur ajout de **8, 50, 100 ou 150** images VAE ou DDPM. Garder les mêmes images réelles de test, le même extracteur, le même nombre de voisins et le même seuil. Consigner les scores individuels, les décisions et les voisins synthétiques sélectionnés.

## Résultats et limites

### Comparaison des générateurs

| Indicateur | VAE | DDPM |
| :---- | ----: | ----: |
| Images générées | 150 | 150 |
| Temps de génération cumulé | 0,367 s | 102,789 s |
| Temps moyen par image | 2,45 ms | 685,26 ms |
| SSIM moyen entre images du même groupe à 64 × 64 | 0,9954 | 0,4069 |

Le SSIM interne des images réelles est de 0,8597. La valeur élevée du VAE traduit une forte ressemblance entre ses productions et suggère une diversité limitée. Le DDPM produit des variations plus marquées, avec du bruit et des déformations. Une diversité élevée ne garantit pas des images réalistes. Les temps correspondent à des résolutions et à des méthodes d’échantillonnage différentes.

### Détection sur les mêmes 42 images réelles

| Références | AUROC | Précision | Rappel | F1 | Exactitude |
| :---- | ----: | ----: | ----: | ----: | ----: |
| Réelles seules | 0,9781 | 96,43 % | 84,38 % | 0,9000 | 85,71 % |
| Réelles \+ VAE, quatre volumes | 0,9781 | 96,43 % | 84,38 % | 0,9000 | 85,71 % |
| Réelles \+ DDPM, quatre volumes | 0,9781 | 96,43 % | 84,38 % | 0,9000 | 85,71 % |

La classe positive correspond aux bouteilles défectueuses.

| Classe réelle | Prédiction conforme | Prédiction défectueuse |
| :---- | ----: | ----: |
| Conforme | 9 | 1 |
| Défectueuse | 5 | 27 |

Les cinq défauts manqués comprennent trois petites cassures et deux contaminations. Avec 150 références VAE supplémentaires, une seule image du test voit son score changer, sans franchir le seuil. Aucune référence DDPM n’est sélectionnée parmi les cinq voisins du test.

**Pourquoi les faux négatifs persistent-ils ?** Lorsque l’extracteur, les références initiales, le seuil et le nombre de voisins restent fixes, ajouter des références conformes peut seulement maintenir ou réduire la distance moyenne aux cinq voisins les plus proches. Une image déjà sous le seuil ne peut donc pas le franchir vers le haut. Cette propriété limite l’effet attendu de cette stratégie d’augmentation. Une autre expérience pourrait étudier l’apprentissage de l’extracteur ou l’ajout de défauts synthétiques dans un protocole supervisé.

### Assistant, validation et ressources

| Mesure | Observation |
| :---- | :---- |
| Entraînement et génération d’images | Google Colab, GPU Tesla T4 |
| Pic de VRAM relevé | Environ 0,34 Gio pour l’entraînement du VAE et 0,154 Gio pour la génération DDPM |
| Détection sur CPU | 42 images en 43,89 s, environ 1,04 s par image |
| Qwen sur CPU | 1,77 Gio de RAM supplémentaire au chargement, 41,36 s en moyenne pour les deux réponses V3 |
| Mode rapide, test d’intégration | 7,84 s par produit en moyenne sur deux exemples, avec validation simulée et PDF, hors initialisation |
| Processus du test d’intégration | 134,74 Mio de RAM au début et 600,23 Mio à la fin, 42 contrôles réussis sur 42 |

Les relevés de RAM du processus sont ponctuels. Les mesures de deux rapports donnent un ordre de grandeur. Elles ne permettent pas d’estimer les performances en charge.

Sur les deux produits étudiés, le prompt V3 a satisfait 22 des 24 contrôles du vérificateur initial. Aucun des six textes produits avec V1, V2 et V3 n’a été accepté intégralement. Le vérificateur amélioré a correctement traité 16 des 20 nouveaux scénarios manuels. Il a rejeté les 12 textes incorrects et accepté 4 des 8 textes valides. Les rejets excessifs restent une limite.

Les six corrections simulées utilisent les annotations connues. Le résultat de 42 décisions correctes après correction illustre un scénario idéal. Il ne mesure ni les performances du détecteur seul ni celles d’opérateurs réels.

## Tests et dépannage

Lancer les scripts ci-dessous depuis la racine avec l’environnement actif. Les scripts reçoivent le chemin du projet comme premier argument.

```sh
python -I tests/check_detector.py .
python -I tests/check_business_modules.py .
python -I tests/check_end_to_end.py .
```

Le test global importe les neuf modules et analyse `067.png` et `015.png`. Il contrôle les scores, les rapports structurés, la simulation et les PDF. Les 42 contrôles portent sur **deux exemples**. L’évaluation statistique du détecteur porte sur **42 images**. Les sorties de ce test sont dans `results/assistant/integration_tests/end_to_end/`.

Les tests de reproduction linguistique utilisent les JSON provisoires d’origine dans `results/assistant/reports/provisional/`. Les tests avec réponses simulées vérifient l’intégration logicielle. Pour tester une inférence réelle, sélectionner le mode génératif et vérifier la présence du texte original et des mesures de génération dans le JSON.

| Symptôme | Vérification ou solution |
| :---- | :---- |
| `ModuleNotFoundError: quality_assistant` | Vérifier `src/quality_assistant/__init__.py` et lancer l’application depuis la racine. |
| Références manquantes | Vérifier le montage Drive, le dossier `data/bottle/train/good/` et les chemins du CSV. |
| Mode génératif absent | Vérifier le fichier GGUF et l’import de `llama_cpp`, puis redémarrer le serveur. |
| Erreur `libc.musl-x86_64.so.1` | Recompiler la bibliothèque dans l’environnement CPU avec les options indiquées plus haut et `python -m pip install --force-reinstall --no-cache-dir --no-deps --no-binary=llama-cpp-python llama-cpp-python==0.3.18`. |
| Avertissement de dépréciation TorchScript | L’export actuel utilise `torch.jit.load`. Prévoir une migration et comparer à nouveau les scores avant de changer de format. |
| Images cassées ou lien interne Colab inaccessible | Utiliser le notebook V3, relancer ses trois cellules et ouvrir le nouveau lien. La dernière cellule récupère le dernier rapport sur Drive. |
| Correction refusée | Saisir un identifiant, choisir une décision et justifier toute modification de la décision automatique. |

## Sources, licences et usage de l’IA

| Ressource | Utilisation et attribution |
| :---- | :---- |
| [MVTec AD](https://www.mvtec.com/research-teaching/datasets/mvtec-ad) | Images, annotations et masques. Bergmann et al., *MVTec AD — A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection*, CVPR 2019\. Licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), usage commercial exclu. |
| [ResNet18 de TorchVision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html) | Architecture préentraînée sur ImageNet, utilisée pour l’extraction de caractéristiques. He et al., *Deep Residual Learning for Image Recognition*, CVPR 2016\. Respecter les conditions relatives aux poids et aux données d’origine. |
| [Kingma et Welling, Auto-Encoding Variational Bayes](https://arxiv.org/abs/1312.6114) | Fondements du VAE. |
| [Ho et al., Denoising Diffusion Probabilistic Models](https://arxiv.org/abs/2006.11239) et [Song et al., Denoising Diffusion Implicit Models](https://arxiv.org/abs/2010.02502) | Diffusion et comparaison des stratégies d’échantillonnage. |
| [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) | Modèle de rédaction local sous licence Apache 2.0, exécuté avec [llama-cpp-python](https://github.com/abetlen/llama-cpp-python). |
| Supports du cours | Énoncé du mini-projet, Cours et TPs |
| Bibliothèques tierces | PyTorch, TorchVision, NumPy, pandas, scikit-learn, Joblib, Pillow, Matplotlib, psutil, Gradio, ReportLab, PyMuPDF et Hugging Face Hub. Versions consignées dans les fichiers de dépendances. |

**Déclaration d’assistance par IA.** ChatGPT et Codex ont été utilisés pour réviser du code et diagnostiquer des erreurs. Qwen intervient dans le prototype pour proposer un texte à partir des mesures. Le détecteur calcule les scores et les décisions. Le vérificateur contrôle les propositions de Qwen avant leur intégration au rapport.

**Diffusion du projet.** Conserver hors Git les clés et jetons, les images du jeu de données, les poids volumineux, les environnements virtuels et les journaux contenant des informations personnelles. Pour toute redistribution, conserver les mentions d’attribution et vérifier les conditions des ressources incluses, y compris les images intégrées aux PDF.