"""The notebook catalogue in French (notebooks.html with the site in French).

make_notebooks.py puts these in catalogue.json, next to the English, and stops if a notebook,
a section or a term has none: add its French here when adding a notebook. The notebooks
themselves stay in English.
"""

SECTIONS = {
    "arvest": {"title": "Les bases d'Arvest", "about": "Se connecter, ajouter des contenus, construire des manifestes : les étapes sur lesquelles reposent tous les autres notebooks."},
    "workflows": {"title": "Chaînes de traitement", "about": "Des méthodes d'apprentissage automatique sur vos propres documents, avec leurs résultats renvoyés dans Arvest sous forme de documents interactifs."},
    "pictoria": {"title": "Exercices PictorIA", "about": "Un notebook par corpus du hackathon PictorIA et par défi (Archives nationales)."},
    "fsa": {"title": "Exercices FSA / OWI", "about": "Sur les photographies FSA/OWI de la Bibliothèque du Congrès, libres d'utilisation."},
}

# Tasks, media, levels and needs: the same English text gets the same French everywhere.
TERMS = {
    # tasks
    "Add content": "Ajouter des contenus",
    "Classify": "Classer",
    "Compare & group": "Comparer et regrouper",
    "Explore": "Explorer",
    "Extract": "Extraire",
    "Get started": "Premiers pas",
    "Describe": "Décrire",
    "Organise": "Organiser",
    "Annotate": "Annoter",
    "Measure": "Mesurer",
    "Network": "Réseau",
    "Search": "Rechercher",
    "Segment": "Segmenter",
    "Transcribe": "Transcrire",
    # media (a notebook's media are joined by " · ")
    "Any": "Tous",
    "Any · Metadata": "Tous · Métadonnées",
    "IIIF manifests": "Manifestes IIIF",
    "Images": "Images",
    "Video": "Vidéo",
    "Audio": "Son",
    "Metadata": "Métadonnées",
    "Text (descriptions)": "Texte (descriptions)",
    "Images · Text (descriptions)": "Images · Texte (descriptions)",
    "Plans saved from Arvest Learn (for the reading); an Arvest account for the last step":
        "Des plans enregistrés depuis Arvest Learn (pour la lecture) ; un compte Arvest pour la dernière étape",
    "First pages saved from Arvest Learn (for the reading); an Arvest account for the last step":
        "Des premières pages enregistrées depuis Arvest Learn (pour la lecture) ; un compte Arvest pour la dernière étape",
    "Cards saved from Arvest Learn (for the reading); an Arvest account for the last step":
        "Des fiches enregistrées depuis Arvest Learn (pour la lecture) ; un compte Arvest pour la dernière étape",
    # levels
    "Beginner": "Débutant",
    "Intermediate": "Intermédiaire",
    "Advanced": "Avancé",
    # needs
    "An Arvest account ([arvest.app](https://arvest.app))": "Un compte Arvest ([arvest.app](https://arvest.app))",
    "An Arvest account with video documents whose video is a file (uploaded to Arvest, or a direct link)":
        "Un compte Arvest avec des documents vidéo dont la vidéo est un fichier (téléversé dans Arvest, ou un lien direct)",
    "An Arvest account; a CSV list of records (or Arvest Learn's examples)": "Un compte Arvest ; une liste de notices en CSV (ou les exemples d'Arvest Learn)",
    "An Arvest account, addresses of IIIF manifests": "Un compte Arvest, des adresses de manifestes IIIF",
    "An Arvest account, addresses of online media you may use": "Un compte Arvest, des adresses de médias en ligne que vous avez le droit d'utiliser",
    "An Arvest account; images in your Arvest documents, or the example (FSA colour photographs)":
        "Un compte Arvest ; des images dans vos documents Arvest, ou l'exemple (photographies couleur de la FSA)",
    "Images saved from Arvest Learn (pages of several dossiers); an Arvest account for the last step":
        "Des images enregistrées depuis Arvest Learn (pages de plusieurs dossiers) ; un compte Arvest pour la dernière étape",
    "An Arvest account (your documents, or Arvest Learn's examples)": "Un compte Arvest (vos documents, ou les exemples d'Arvest Learn)",
    "An Arvest account (your image documents, or Arvest Learn's examples)": "Un compte Arvest (vos documents image, ou les exemples d'Arvest Learn)",
    "An Arvest account (your video documents, uploaded to Arvest or linked from PeerTube, not YouTube; or Arvest Learn's examples)": "Un compte Arvest (vos documents vidéo, téléversés dans Arvest ou liés depuis PeerTube, pas YouTube ; ou les exemples d'Arvest Learn)",
    "An Arvest account (your video documents, or Arvest Learn's examples)": "Un compte Arvest (vos documents vidéo, ou les exemples d'Arvest Learn)",
    "An Arvest account (your video or sound documents, or Arvest Learn's examples)": "Un compte Arvest (vos documents vidéo ou son, ou les exemples d'Arvest Learn)",
    "An Arvest account (your documents, for instance a corpus added from Arvest Learn; or its examples)": "Un compte Arvest (vos documents, par exemple un corpus ajouté depuis Arvest Learn ; ou ses exemples)",
    "An Arvest account; a few files (images, videos, sounds), or example photographs": "Un compte Arvest ; quelques fichiers (images, vidéos, sons), ou des photographies d'exemple",
    "Nothing": "Rien",
    "Nothing to start (the images are free to use); an Arvest account for the last step":
        "Rien pour commencer (les images sont libres d'utilisation) ; un compte Arvest pour la dernière étape",
    "Nothing to start; an Arvest account for the last step": "Rien pour commencer ; un compte Arvest pour la dernière étape",
    "Photographs saved from Arvest Learn; an Arvest account for the last step":
        "Des photographies enregistrées depuis Arvest Learn ; un compte Arvest pour la dernière étape",
}

NOTEBOOKS = {
    "connect-and-explore": {
        "title": "Se connecter à Arvest et faire le tour",
        "about": "Vous connecter à votre compte Arvest depuis Python, voir vos documents par dossier et par nature, en choisir un et lire son manifeste IIIF : les premières étapes de tous les autres notebooks.",
        "steps": ["Se connecter à Arvest", "Vos documents et leurs dossiers", "Choisir un document", "Lire son manifeste", "L'ouvrir dans Arvest", "Faire votre premier projet"],
    },
    "upload-media": {
        "title": "Téléverser des fichiers depuis votre ordinateur",
        "about": "Envoyer un lot d'images, de vidéos ou de sons dans Arvest : chacun devient un document, dans un dossier, avec une description et des données que vous choisissez.",
        "steps": ["Choisir les fichiers à téléverser", "Se connecter à Arvest", "En faire des documents", "Leur donner des données"],
    },
    "link-online-media": {
        "title": "Lier des médias déjà en ligne",
        "about": "Faire des documents d'images, de vidéos (YouTube, PeerTube) et de sons déjà sur le web, sans les télécharger.",
        "steps": ["Lister les adresses", "Se connecter à Arvest", "En faire des documents", "Leur donner des données"],
    },
    "link-online-manifests": {
        "title": "Ajouter des manifestes IIIF de bibliothèques et de musées",
        "about": "Beaucoup de bibliothèques, de services d'archives et de musées publient leurs documents sous forme de manifestes IIIF. Ajoutez-en à vos documents Arvest, puis organisez-les avec un dossier et des données.",
        "steps": ["Lister les manifestes", "Se connecter à Arvest", "Les ajouter", "Leur donner des données"],
    },
    "create-image-manifest": {
        "title": "Créer un manifeste IIIF à partir d'une image",
        "about": "Construire pas à pas un manifeste IIIF autour d'images de vos documents Arvest, avec le paquet iiif-prezi3, puis le téléverser et l'ouvrir dans Arvest. Pour finir, la version en une ligne.",
        "steps": ["Se connecter et choisir des images", "Lire leur taille", "Construire le manifeste : canevas, page d'annotations, annotation de peinture, vignette", "Le téléverser et l'ouvrir", "La version rapide"],
    },
    "edit-descriptions": {
        "title": "Modifier titres, descriptions et données dans un tableau",
        "about": "Lire vos documents dans un tableau (titre, description, dossier, données, métadonnées de leur manifeste, métadonnées de bibliothèque), le modifier dans le notebook ou dans un tableur, voir ce qui va changer, puis l'écrire dans Arvest ; les anciennes valeurs peuvent être remises.",
        "steps": ["Se connecter à Arvest", "Choisir des documents", "Les lire dans un tableau", "Modifier le tableau, ici ou dans un tableur", "Voir ce qui va changer",
                  "Écrire les changements dans Arvest", "Les réunir dans un projet", "Remettre les anciennes valeurs (si vous le souhaitez)"],
    },
    "build-project": {
        "title": "Construire un projet par le code",
        "about": "Écrire un projet en JSON : vos documents disposés selon une règle (grille, frise chronologique, une colonne par dossier), des groupes, des liens, des notes et un objet Métadonnées ; l'envoyer dans Arvest, puis le relire et le modifier.",
        "steps": ["Se connecter à Arvest", "Choisir des documents", "Choisir une disposition", "Écrire le JSON du projet", "L'envoyer comme projet", "Le relire et le modifier"],
    },
    "add-a-list": {
        "title": "Ajouter une liste de notices à Arvest",
        "about": "Un tableau CSV, une notice des collections d'Arvest Learn par ligne (PictorIA, FSA / OWI, Café Müller) et vos propres valeurs dans les autres colonnes : chaque notice devient un document de votre Arvest dans le dossier de son corpus, les valeurs ses Données ; une notice déjà présente voit ses Données mises à jour.",
        "steps": ["Votre liste", "Retrouver ses notices", "Se connecter à Arvest", "Voir ce qui va se passer", "Dans votre Arvest", "De retour dans Arvest"],
    },
    "annotations-table": {
        "title": "Des annotations vers et depuis un tableau",
        "about": "Exporter les annotations de vos documents dans un tableau (CSV : texte, mots-clés, zone, moment), et transformer un tableau que vous avez écrit (dans un tableur, ou par un autre programme) en annotations dans Arvest.",
        "steps": ["Se connecter à Arvest", "Choisir des documents", "Leurs annotations en tableau", "Écrire de nouvelles annotations en tableau", "Vérifier les lignes", "Les ajouter dans Arvest"],
    },
    "image-embeddings-projection": {
        "title": "Disposer une collection d'images par ressemblance",
        "about": "Transformer chaque image en vecteur avec un modèle de vision (plongements) et les projeter sur un plan où les images semblables se rapprochent ; puis, dans Arvest, donner à chaque document sa place en données (pour la vue graphe), les disposer dans un projet, et/ou dessiner la carte en image.",
        "steps": ["Choisir les images", "Calculer leurs plongements", "Les projeter en 2D et les regrouper", "Dans Arvest : des données et un projet", "La carte en image"],
    },
    "video-shot-decomposition": {
        "title": "Découper une vidéo en plans",
        "about": "Trouver avec un modèle où les plans d'une vidéo changent, puis en faire des annotations minutées sur la vidéo dans Arvest : une table des matières pour sauter de plan en plan.",
        "steps": ["Choisir une vidéo", "Détecter ses plans", "En annoter une copie de la vidéo", "L'ouvrir dans Arvest"],
    },
    "video-frames-clustering": {
        "title": "Regrouper les images de vidéos",
        "about": "Prélever une image toutes les quelques secondes dans une ou plusieurs vidéos, les disposer par ressemblance et les regrouper : décors, gestes et cadrages récurrents apparaissent d'un enregistrement à l'autre. Dans Arvest, les images deviennent des documents avec leur place en données (pour la vue graphe), disposés dans un projet, et/ou dessinés en une carte.",
        "steps": ["Choisir des vidéos", "Prélever leurs images", "Plongements, projection, regroupement", "Dans Arvest : les images en documents, et un projet", "La carte en image"],
    },
    "speech-recognition": {
        "title": "Transcrire ce qui est dit dans une vidéo",
        "about": "Reconnaître les mots prononcés dans une vidéo ou un son avec Vosk, un modèle de reconnaissance vocale qui tourne dans le notebook, et placer ce qui est dit, phrase par phrase, sur la ligne de temps de la vidéo dans Arvest.",
        "steps": ["Choisir le modèle de la langue parlée", "Choisir une vidéo", "Préparer son son", "Reconnaître les mots", "En annoter une copie de la vidéo"],
    },
    "network-from-metadata": {
        "title": "Dessiner un réseau à partir de vos documents",
        "about": "Relier vos documents à leurs dossiers et aux personnes, lieux ou sujets de leurs métadonnées, dessiner le réseau, et en faire un projet dans Arvest : les documents eux-mêmes, placés selon le réseau, reliés à des notes pour leurs dossiers et leurs valeurs.",
        "steps": ["Choisir des documents", "Construire le réseau : documents, dossiers, valeurs des métadonnées", "Le regarder", "En faire un projet dans Arvest"],
    },
    "pictoria-cadastre-mentions": {
        "title": "Plans cadastraux : trouver les mentions d'une liste fermée",
        "about": "Le défi : repérer les mentions d'une liste fermée (*fabrique, atelier, usine, boutique, porte cochère, magasin…*) sur les plans de Paris (1809-1854). Chercher d'abord dans les descriptions, puis lire les plans eux-mêmes avec un modèle d'écriture manuscrite et comparer : ce que les images montrent et que les descriptions ne disent pas.",
        "steps": ["Charger le corpus", "Chercher la liste fermée dans les descriptions", "Voir où sont les mentions", "Lire des plans enregistrés avec un modèle d'écriture manuscrite",
                  "Comparer les images et les descriptions", "Ajouter les mentions à vos documents Arvest, là où elles sont sur le plan"],
    },
    "pictoria-iad-people": {
        "title": "Inventaires après décès de 1751 : les personnes des descriptions",
        "about": "Le défi : retrouver sur les images les termes des descriptions (*inventaire, prénom, nom, profession, « veuve »…*) et entraîner un modèle à lire les inventaires. Les notes citent chaque personne concernée : mises en tableau, elles donnent les mots qu'un lecteur attend sur chaque première page. Un modèle d'écriture manuscrite lit ensuite des premières pages enregistrées, et l'on compare les deux.",
        "steps": ["Charger le corpus", "Extraire les personnes des notes", "État civil et professions", "Les mots à chercher sur chaque première page",
                  "Lire des premières pages enregistrées avec un modèle d'écriture manuscrite", "Comparer ce qui est lu avec les notes", "Ajouter les personnes et les mots retrouvés à vos documents Arvest"],
    },
    "pictoria-ecclesiastiques-fields": {
        "title": "Fichier des ecclésiastiques : ce que l'inventaire laisse de côté",
        "about": "Le défi : repérer les champs remplis sur les fiches (date de naissance, colonne *Renseignements*) que l'inventaire laisse de côté, en commençant par le diocèse de Périgueux. Les notes sont structurées mais ne donnent jamais de date de naissance : un modèle d'écriture manuscrite lit des fiches enregistrées, et l'on compare ce qu'elles donnent avec les notes.",
        "steps": ["Charger le corpus (31 Mo)", "Découper les notes en champs", "Les prêtres aux notes les plus maigres", "Lire des fiches enregistrées avec un modèle d'écriture manuscrite",
                  "Ce que les fiches ajoutent aux notes", "Ajouter les champs trouvés à vos documents Arvest"],
    },
    "pictoria-photos-objects": {
        "title": "Photographies de la région parisienne : les objets d'une liste fermée",
        "about": "Le défi : mieux identifier les objets visibles sur les photographies, à partir d'une liste fermée (*église, bâtiment, route, rivière, affiche, personne…*). Un modèle « zero-shot » (CLIP) note chaque photographie selon la liste, sans entraînement ; les titres, qui nomment souvent ce qu'ils montrent, servent de contrôle.",
        "steps": ["Charger les descriptions", "Ce que les titres nomment déjà", "Téléverser vos photographies", "Les noter selon la liste", "Comparer avec les titres", "Ajouter les étiquettes à vos documents Arvest"],
    },
    "pictoria-lapie-places": {
        "title": "Photographies aériennes Lapie : les types de lieux",
        "about": "Le défi : reconnaître le type de lieu de chaque photographie aérienne et l'indexer avec le vocabulaire des types de lieux des Archives nationales (Garance). La même notation « zero-shot », avec une liste de types de lieux : remplacez la liste d'exemple par les termes de Garance que vous voulez.",
        "steps": ["Choisir les types de lieux", "Téléverser vos photographies", "Les noter", "Regarder les cas incertains", "Comparer avec les descriptions", "Ajouter les types à vos documents Arvest"],
    },
    "pictoria-emigres-similar": {
        "title": "Présumés émigrés : regrouper les documents qui se ressemblent",
        "about": "Le défi : trouver les documents *types* des dossiers (en-têtes révolutionnaires illustrées, cartes de sûreté, certificats militaires, voire cartes à jouer). Calculer le plongement de chaque image, puis regrouper celles qui se ressemblent : les groupes montrent ce qui revient, sans dire quoi chercher.",
        "steps": ["Téléverser vos images", "Calculer leurs plongements", "Les regrouper", "Regarder chaque groupe", "Comparer avec les dossiers", "Ajouter les groupes à vos documents Arvest"],
    },
    "pictoria-films-descriptions": {
        "title": "Les films : ce que disent leurs descriptions",
        "about": "Le défi porte sur les images animées, mais les films ne sont pas en ligne : leurs instruments de recherche les décrivent, et leurs fichiers viennent des Archives nationales. En attendant, les descriptions disent à quoi s'attendre : dates, formats, mots fréquents.",
        "steps": ["Charger les deux corpus", "Leurs dates", "Leurs mots fréquents", "Enregistrer le résultat dans votre Arvest", "Avec les fichiers des films : les notebooks vidéo"],
    },
    "fsa-colour-palettes": {
        "title": "Photographies couleur de la FSA : palettes par année et par lieu",
        "about": "Les diapositives couleur de la FSA et de l'OWI (1939-1944) comptent parmi les premières photographies documentaires en couleur des États-Unis. Mesurer la palette de chacune, puis comparer les palettes par année et par État.",
        "steps": ["Charger le corpus", "Télécharger les images (en douceur)", "Mesurer chaque palette", "Comparer par année et par État", "Les ajouter à votre Arvest, avec leurs palettes"],
    },
}
