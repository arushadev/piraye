<!-- Add handwritten release notes below this line. -->

- Piraye imports silently and initializes predefined tokenizer pipelines on
  first access. NLTK word and sentence tokenizers work without downloaded data.
- Multilingual normalization fills in missing Persian, Arabic, and English
  defaults and uses the main normalizer for unknown or undetected languages.
  Word and sentence modes honor the supplied tokenizer. Mixed mode uses
  Lingua's segment boundaries and rejects a custom tokenizer at build time.
- Builders keep caller configurations separate and resolve defaults on each
  build. An unknown main language now raises `ValueError` during construction.
- Token positions are half-open source offsets. spaCy word tokens stop at their
  actual end, and regex tokenizers skip zero-length matches. Regex and NLTK
  tokenizers keep their cleaned-content defaults. Set `source_preserving=True`
  to return the exact source slice. The default transition is planned for
  Release C.
- Tokenizer pipelines keep partially overlapping spans as siblings and preserve
  whole subtrees in either stage order. Identical spans take the later stage's
  type and combine their children. Invalid custom spans raise `ValueError` with
  the stage and position.
- Multilingual word and sentence normalization uses the text at the token's
  source offsets, including when the supplied tokenizer returns transformed
  content.
