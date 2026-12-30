# Contrat : `sources.opml`

Seul fichier à modifier pour ajouter ou retirer une source (FR-001, SC-005). Format OPML 2.0, importable dans un lecteur RSS.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<opml version="2.0">
  <head><title>super_rss — sources</title></head>
  <body>
    <outline type="rss" text="CERT-FR" title="CERT-FR" xmlUrl="https://www.cert.ssi.gouv.fr/feed/"/>
  </body>
</opml>
```

- **Une source** : un élément `outline` avec `xmlUrl`. Son nom est `title` ou, à défaut, `text`.
- **Ordre** : il compte. Si un article figure dans deux flux, la première source l'emporte (FR-005).
- **Dossiers** : les éléments sans `xmlUrl` sont ignorés, mais les sources qu'ils contiennent sont lues. Un fichier exporté
  d'un lecteur RSS fonctionne donc tel quel.
- **Source mal saisie** : sans nom, ou avec le nom ou l'adresse d'une source qui la précède. Elle n'est pas lue et elle est
  signalée ; les autres sont lues (FR-001).
- **Fichier illisible** : absent, XML invalide ou aucune source valide. Le run est alors en échec, avec la cause (spec 003,
  FR-008).
