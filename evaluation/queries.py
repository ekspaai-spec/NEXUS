from dataclasses import dataclass


@dataclass
class EvalQuery:
    text: str
    expected_title: str
    expected_phrase: str


@dataclass
class TopicSpec:
    title: str
    phrase: str
    keyword: str
    variant: str


def build_queries() -> list[EvalQuery]:
    topics = [
        TopicSpec("KURUMSAL-GUVENLIK-POLITIKASI", "sıfır güven mimarisi", "ağ erişimi", "sıfır güvenli mimaride"),
        TopicSpec("FINANSAL-RAPOR-2025", "nakit akış projeksiyonu", "bütçe", "nakit akışında projeksiyonda"),
        TopicSpec("TEKNIK-MIMARLIK-REHBERI", "mikroservis iletişim deseni", "servis", "mikroservisli iletişimde"),
        TopicSpec("INSAN-KAYNAKLARI-ELKITABI", "performans değerlendirme döngüsü", "hedef", "performanslı değerlendirmede"),
        TopicSpec("VERI-GIZLILIK-KURALLARI", "kişi verisi saklama süresi", "rıza", "kişisel verilerde saklamada"),
        TopicSpec("PROJE-YONETIM-PROSEDURU", "risk kayıt defteri", "proje", "riskli kayıtlarda"),
        TopicSpec("MUSTERI-DESTEK-KILAVUZU", "destek talebi eskalasyon yolu", "talep", "destekli taleplerde"),
        TopicSpec("SATIN-ALMA-SURECI", "tedarikçi değerlendirme matrisi", "sözleşme", "tedarikçilerde değerlendirmede"),
        TopicSpec("AR-GE-STRATEJISI", "araştırma portföyü dengelemesi", "yenilik", "araştırmalı portföyde"),
        TopicSpec("DEPREM-ACIL-PLANI", "toplanma alanı yönlendirmesi", "tatbikat", "toplanmalı alanlarda"),
    ]
    direct_templates = [
        "{phrase} nasıl uygulanır?",
        "Kurumumuzda {phrase} konusunda politika nedir?",
        "{phrase} ile ilgili yükümlülükler nelerdir?",
    ]
    indirect_templates = [
        "{keyword} alanında {variant} yaklaşımı nasıl kurulur?",
        "{variant} süreçlerinde {keyword} yönetimi nasıl yürütülür?",
    ]
    queries: list[EvalQuery] = []
    for topic in topics:
        for template in direct_templates:
            queries.append(
                EvalQuery(
                    text=template.format(phrase=topic.phrase, keyword=topic.keyword),
                    expected_title=topic.title,
                    expected_phrase=topic.phrase,
                )
            )
        for template in indirect_templates:
            queries.append(
                EvalQuery(
                    text=template.format(variant=topic.variant, keyword=topic.keyword),
                    expected_title=topic.title,
                    expected_phrase=topic.phrase,
                )
            )
    return queries
