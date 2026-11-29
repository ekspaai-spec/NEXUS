from dataclasses import dataclass


@dataclass
class CorpusDoc:
    title: str
    classification: str
    text: str


def _paragraph(sentences: list[str]) -> str:
    return " ".join(sentences)


def build_corpus() -> list[CorpusDoc]:
    topics = [
        ("KURUMSAL-GUVENLIK-POLITIKASI", "internal", "sıfır güven mimarisi",
         ["Ağ erişimleri varsayılan olarak reddedilir ve yalnızca yetkilenmiş roller için açılır.",
          "Kimlik doğrulama tüm servis katmanlarında merkezi olarak yönetilir.",
          "Cihaz uyumluluk durumu her bağlantı öncesinde doğrulanır.",
          "Ağ bölümleri arası trafik yalnızca kayıtlı akış kurallarıyla geçer.",
          "Yetki devri en düşük ayrıcalık ilkesine göre dar tutulur.",
          "Oturum jetonları kısa ömürlü tutulur ve yenileme katı denetlenir.",
          "Güvenlik olayları merkezi kayıt sistemine anlık iletilir.",
          "Erişim politikaları üç ayda bir gözden geçirilir ve güncellenir."]),
        ("FINANSAL-RAPOR-2025", "internal", "nakit akış projeksiyonu",
         ["Operasyonel gelir kalemleri çeyrek bazında ayrıştırılarak izlenir.",
          "Sabit maliyet grubu yıllık bütçe tavanına bağlı tutulur.",
          "Döviz kuru dalgalanmaları korunma araçlarıyla dengelenir.",
          "Alacak tahsil süresi aylık yönetim raporlarında yayınlanır.",
          "Yatırım harcamaları onam komitesi kararıyla taahhüt edilir.",
          "Borçlanma araçları vade profiline göre yeniden yapılandırılır.",
          "Bütçe sapmaları yüzde beşi aşan kalemlerde açıklanır.",
          "Likidite tamponu en az üç aylık işletme giderini karşılar."]),
        ("TEKNIK-MIMARLIK-REHBERI", "public", "mikroservis iletişim deseni",
         ["Servisler arası çağrılar zaman aşımı ve yeniden deneme politikasıyla korunur.",
          "Veri modelleri sürümleme kurallarına bağlı olarak yayımlanır.",
          "Gözlemlenebilirlik uçları merkezi izleme paneline bağlanır.",
          "Dağıtık izleme kayıtları istek başına benzersiz kimlikle işaretlenir.",
          "Yapılandırma değerleri ortam bazlı ayrı depolarda tutulur.",
          "Şema değişiklikleri geriye dönük uyumluluk testinden geçer.",
          "Kapasite planlaması çeyreklik yük testleriyle doğrulanır.",
          "Sürüm dalları otomatik derleme hattında doğrulanır."]),
        ("INSAN-KAYNAKLARI-ELKITABI", "public", "performans değerlendirme döngüsü",
         ["Yıllık hedefler lider ile birlikte başlangıçta netleştirilir.",
          "Ara gözden geçirme toplantıları altı aylık periyotta yapılır.",
          "Geri bildirim kayıtları çalışan portalında şeffaf biçimde paylaşılır.",
          "Yetkinlik geliştirme planları rol beklentileriyle eşleştirilir.",
          "Kariyer patikaları yatay ve dikey hareket seçenekleri sunar.",
          "Ücret gözden geçirme aralığı pazar kıyaslamasına dayanır.",
          "İşe alım süreçleri yapılandırılmış mülakat formuna bağlıdır.",
          "Ayrılık görüşmelerinde öğrenilen dersler kayıt altına alınır."]),
        ("VERI-GIZLILIK-KURALLARI", "restricted", "kişi verisi saklama süresi",
         ["Veri envanteri yıllık bazda güncellenen kayıtlarla yönetilir.",
          "Aydınlatma yükümlülükleri başvuru kanallarında açıkça belirtilir.",
          "Açık rıza kayıtları zaman damgasıyla arşivlenir.",
          "Veri ihlal bildirimi yirmi dört saat içinde yapılır.",
          "Üçüncü taraf veri aktarımları sözleşme maddesiyle sınırlandırılır.",
          "Silme talepleri otuz gün içinde sonuçlandırılır.",
          "Erişim yetkileri rol bazlı matrisle sınırlandırılır.",
          "Anonimleştirme işlemleri bağımsız kontrolle doğrulanır."]),
        ("PROJE-YONETIM-PROSEDURU", "internal", "risk kayıt defteri",
         ["Proje charter belgesi onay akışına tabi tutulur.",
          "Kilometre taşları haftalık durum toplantısında izlenir.",
          "Kaynak planı kapasite takvimiyle mutabık kılınır.",
          "Değişiklik talepleri etki analizi sonrası karara bağlanır.",
          "Paydaş iletişimi tanımlı matris üzerinden yürütülür.",
          "Bütçe tüketimi aylık bazda üst yönetime raporlanır.",
          "Kapanış kriterleri kabul testleriyle doğrulanır.",
          "Ders öğrenilenler toplantısı her faz sonunda yapılır."]),
        ("MUSTERI-DESTEK-KILAVUZU", "public", "destek talebi eskalasyon yolu",
         ["Talepler önem derecesine göre otomatik olarak sınıflandırılır.",
          "İlk yanıt süresi hizmet seviyesi hedefine bağlıdır.",
          "Tekrar eden arızalar bilgi tabanı makalesiyle çözülür.",
          "Vardiya devri özet kaydıyla eksiksiz teslim edilir.",
          "Müşteri memnuniyeti anketi talep kapanışında gönderilir.",
          "Kritik olaylar yönetim bilgilendirme hattına bağlanır.",
          "Çözüm süreleri aylık performans raporunda izlenir.",
          "Bilgi tabanı içerikleri çeyreklik doğrulamadan geçer."]),
        ("SATIN-ALMA-SURECI", "internal", "tedarikçi değerlendirme matrisi",
         ["Talep toplama belgesi en az üç teklifle tamamlanır.",
          "Sözleşme taslakları hukuk incelemesinden geçer.",
          "Fiyat kıyaslaması toplam sahip olma maliyetiyle yapılır.",
          "Teslim performansı çeyreklik puanlamayla izlenir.",
          "Uygunluk beyanları ihale öncesi doğrulanır.",
          "Ödeme planı kabul test sonuçlarına bağlanır.",
          "Çıkar çatışması beyanı imza aşamasında alınır.",
          "Sözleşme yenileme kararı performans geçmişine dayanır."]),
        ("AR-GE-STRATEJISI", "internal", "araştırma portföyü dengelemesi",
         ["Yenilik temasları üç yıllık ufuk planıyla belirlenir.",
          "Prototip çalışmalar hedef ölçütlerle değerlendirilir.",
          "Fikir havuzu girişleri çeyreklik seçim kurulunda incelenir.",
          "Bilişsel maliyetler aşama kapılarında gözden geçirilir.",
          "İş birliği anlaşmaları entelektüel mülkiyet hükümleriyle sınırlandırılır.",
          "Deneysel sonuçlar açık veri formatında arşivlenir.",
          "Patent başvuruları stratejik değer filtresinden geçer.",
          "Yetenek havuzu teknik takip programlarıyla desteklenir."]),
        ("DEPREM-ACIL-PLANI", "restricted", "toplanma alanı yönlendirmesi",
         ["Acil durum ekibi rol dağılımı yıllık tatbikatta doğrulanır.",
          "Tahliye rotaları kat planlarında renk koduyla işaretlenir.",
          "Yedek iletişim hatları tatbikatta test edilir.",
          "İlk yardım çantaları sabit kontrol noktalarında tutulur.",
          "Personel sayımı toplanma noktalarında tamamlanır.",
          "Kritik operasyonlar yedek tesis devrey alma planına bağlıdır.",
          "Acil durum iletişim zinciri her çeyrekte doğrulanır.",
          "Eğitim kayıtları personel dosyalarında güncel tutulur."]),
    ]

    corpus: list[CorpusDoc] = []
    for title, classification, phrase, pool in topics:
        intro = _paragraph([
            f"Bu belge {title.lower()} kapsamındaki yönlendirmeleri tanımlar.",
            f"Belgedeki kurallar ilgili tüm birimler için bağlayıcıdır.",
            "Ayrıntılar ilgili bölümler altında açıklanır.",
        ])
        key_open = f"Bu kapsamda {phrase} kuralları belirleyicidir ve aksiyon planı buna göre kurulur."
        key_close = f"Değerlendirmelerin sonuçları {phrase} uygulamasının etkinliğini gösterir."
        sections = []
        for section_index in range(6):
            sentences = [pool[(i + section_index * 3) % len(pool)] for i in range(14)]
            if section_index == 0:
                sentences.insert(0, key_open)
            if section_index == 5:
                sentences.append(key_close)
                sentences.append(f"Bu bölüm {title.lower()} dokümanının kapanış hükümlerini içerir.")
            sections.append(_paragraph(sentences))
        text = "\n\n".join([intro] + sections)
        corpus.append(CorpusDoc(title=title, classification=classification, text=text))
    return corpus
