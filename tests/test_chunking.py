from nexus.chunking import chunk_pages


def test_chunks_respect_max_words():
    sentence = "Bu cümle sentetik deneme amaçlıdır."
    pages = [(1, " ".join([sentence] * 200))]
    chunks = chunk_pages(pages, max_words=50)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.token_count <= 50
        assert chunk.page_start == 1
        assert chunk.page_end == 1


def test_chunks_span_pages():
    pages = [(1, "Birinci sayfa metni."), (2, "İkinci sayfa metni."), (3, "Üçüncü sayfa metni.")]
    chunks = chunk_pages(pages, max_words=400)
    assert len(chunks) == 1
    assert chunks[0].page_start == 1
    assert chunks[0].page_end == 3


def test_seq_monotonic_and_unique():
    pages = [(1, "Paragraf bir.\n\nParagraf iki.\n\nParagraf üç.")]
    chunks = chunk_pages(pages)
    seqs = [chunk.seq for chunk in chunks]
    assert seqs == sorted(set(seqs))
    assert seqs[0] == 0


def test_long_paragraph_split_by_sentences():
    long_paragraph = " ".join(f"Cümle {index} burada yer alır." for index in range(100))
    chunks = chunk_pages([(1, long_paragraph)], max_words=60)
    assert len(chunks) > 1
    assert all("Cümle 0" not in chunk.text for chunk in chunks[1:])
