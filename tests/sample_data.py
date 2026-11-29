PUBLIC_TEXT = (
    "Bu belge genel kullanıma açık sentetik bir örnektir.\n\n"
    "NEXUS kurumsal anlam katmanı rol bazlı erişim ilkesine uyar. "
    "Hibrit arama değerlendirmesi sentetik Türkçe metinlerle yapılır. "
    "Kaynak gösterimi zorunludur."
)

INTERNAL_TEXT = (
    "Bu belge yalnızca kurum içi kullanım içindir.\n\n"
    "Analyst rolü bu belgeye erişebilir. Viewer rolü erişemez. "
    "Denetim kayıtları tüm erişim olaylarını saklar."
)

RESTRICTED_TEXT = (
    "Bu belge kısıtlı sınıftadır ve yalnızca admin rolü erişebilir.\n\n"
    "Gizli proje SENTETIK-KISITLI kapsam bilgileri burada yer alır. "
    "Yetkisiz erişim denemeleri reddedilir ve kayıt altına alınır."
)


def text_bytes(text: str) -> bytes:
    return text.encode("utf-8")

