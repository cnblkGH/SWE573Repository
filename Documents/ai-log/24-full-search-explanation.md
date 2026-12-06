# AI output 24: search across everything on a craft page (#42)

The AI assistant's explanations and code snippets for #42, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 24.

# Part 1: what the issue needs

## 1. What to search, and how much each field counts

Searching only the name stopped being enough once crafts had parts, details, stories and contributors. PostgreSQL full-text search can weigh parts of a text differently (A highest, D lowest):

| Weight | Text |
| --- | --- |
| A | name |
| B | materials (also those of parts), part names, technique, tools, maker |
| C | details (names and values), category, country, region, contributor's name |
| D | description, how it was made, culture |

## 2. One stored search text instead of joins on every search

Searching a dozen fields across four tables on every request needs many joins and can't use an index. Instead, each craft gets two stored fields:

- `search_vector`: a `SearchVectorField` with the weighted text, and a GIN index
- `search_name`: the normalized name, for "part of the name" and for typos

The `simple` configuration, not `english`: craft and place names come from many languages, and stemming English words would mangle them. To still find "mulberry" from "mulber", search each word as a prefix (`word:*`), and require every word (`&`).

## 3. Accents and Turkish letters

"kutahya" has to find Kütahya. PostgreSQL's `unaccent` extension would do it in the database, but Python can do it before indexing and before searching, with no extension: `unicodedata.normalize("NFKD")` and dropping the combining marks. NFKD doesn't split Turkish ı (dotless i) or a few other letters (ß, ø, æ, đ, ł), so translate those first.

## 4. Typos

`pg_trgm` compares trigrams: `TrigramWordSimilarity(phrase, "search_name")` above 0.5 finds "kilim" from "kilm". Only against the name: on long texts it would match too much. The extension is added by a migration (`TrigramExtension`); it is a "trusted" extension, so the database's owner can create it, on Render and in Docker.

## 5. Ranking

1. crafts whose name contains the search
2. `SearchRank` of the vector (NULLs last)
3. trigram similarity
4. name

## 6. Keeping the search text current

The text depends on other tables: materials, parts, the category, the contributor's name. Rebuild a craft's text when any of them changes, with signals:

- `post_save` of a craft; `post_save` / `post_delete` of a part
- `m2m_changed` of the craft's and the parts' materials (both directions)
- `post_save` of a material (renamed), a category (renamed) and a user (name changed; not on login, which only saves `last_login`)

The rebuild writes with `queryset.update()`, which doesn't send `post_save`, so it can't loop. Code that changes rows with `update()` or deletes materials sends no signals, so merging materials and moving crafts between categories call the rebuild themselves.

A data migration can't safely build the vectors with the real models (later migrations add fields the old migration doesn't know), so the migration only fills `search_name`, and a command, `rebuild_search`, builds every vector. `build.sh` and the Docker entrypoint run it on every deploy.

## 7. "Matched in …"

For each result on the page whose name didn't match, check the fields in order of weight and show at most two: "part: Soundboard (Spruce)", "material: Wool", "culture". Only when there is a search, with the materials, parts and author prefetched, so the number of queries doesn't grow with the results.

## 8. Tests

- normalizing; each kind of field; part of a word; every word must match
- accents; a typo in the name
- ranking with "matched in"
- hidden crafts only for their owner and staff
- the map and the list agree; other filters still combine
- query count with more results
- the search staying current after renaming a material, adding a part, merging materials, moving crafts between categories, changing a contributor's name
- the rebuild command

One existing test changes: "ANATOL" now also, correctly, matches the culture "Central Anatolia" of the other test crafts, so the "part of the name" test searches "NATOLIAN KIL".

# Part 2: snippets

## Normalizing

```python
SPECIAL = str.maketrans({"ı": "i", "İ": "I", "ß": "ss", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "đ": "d", "ł": "l", "Ł": "L"})


def normalize(text):
    text = str(text or "").translate(SPECIAL)
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char)).lower()
```

## Searching

```python
def search(crafts, text):
    words = terms(text)
    if not words:
        return crafts
    phrase = " ".join(words)
    query = SearchQuery(" & ".join(f"{word}:*" for word in words), search_type="raw", config=CONFIG)
    return (
        crafts.annotate(
            name_hit=Case(When(search_name__contains=phrase, then=Value(1)), default=Value(0), output_field=IntegerField()),
            rank=SearchRank(F("search_vector"), query),
            similarity=TrigramWordSimilarity(Value(phrase), "search_name"),
        )
        .filter(Q(search_vector=query) | Q(search_name__contains=phrase) | Q(similarity__gt=SIMILARITY))
        .order_by("-name_hit", F("rank").desc(nulls_last=True), "-similarity", "name", "pk")
    )
```
