<!-- Add handwritten release notes below this line. -->

- Piraye imports silently and initializes predefined tokenizer pipelines on
  first access. NLTK word and sentence tokenizers work without downloaded data.
- Multilingual normalization fills in missing Persian, Arabic, and English
  defaults and uses the main normalizer for unknown or undetected languages.
  Word and sentence modes honor the supplied tokenizer. Mixed mode uses
  Lingua's segment boundaries and rejects a custom tokenizer at build time.
- Builders keep caller configurations separate and resolve defaults on each
  build. An unknown main language now raises `ValueError` during construction.
