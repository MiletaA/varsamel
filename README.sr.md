# Varsamel

**Mašinsko prevođenje sa engleskog na srpski, latinicom ili ćirilicom, model treniran od nule na srpskom jeziku.**

[English](README.md) · [Rezultati](#rezultati) · [Brzi početak](#brzi-početak) · [Kako je napravljen](#kako-je-napravljen) · [Ograničenja](#ograničenja)

Varsamel prevodi engleski tekst na standardni (ekavski) srpski i piše direktno onim pismom koje izaberete. Napravljen je za [EBL](#o-ebl-u), aplikaciju za čitanje, i radi bez interneta na običnom laptopu. Čuva oznake iz softvera kao što su `%s` i `{name}`.

Na testu FLORES-200 Varsamel postiže **61,97 chrF++**. To je najbolji rezultat među sistemima koje smo testirali, i jasno je ispred Metinog modela NLLB-200 (54,5 milijardi parametara), ranijeg EBL prevodioca i Helsinkijevog OPUS-MT. Prednost od 0,38 boda nad Mozilinim prevodiocem u Firefoksu je u okviru statističke greške, pa su za sada izjednačeni.

| Engleski | Varsamel, latinica | Varsamel, ćirilica |
| --- | --- | --- |
| The meeting with the mayor starts tomorrow at 10 o'clock. | Sastanak sa gradonačelnikom počinje sutra u 10 časova. | Састанак са градоначелником почиње сутра у 10 часова. |
| Could not open file %s: permission denied. | Ne mogu da otvorim datoteku „%s“: ovlašćenje je odbijeno. | Не могу да отворим датотеку „%s“: овлашћење је одбијено. |

---

## Brzi početak

Potreban je Python 3.10 ili noviji. Grafička kartica nije obavezna.

```bash
git clone https://github.com/MiletaA/varsamel.git
cd varsamel
pip install -r requirements.txt
```

Sa stranice [Releases](https://github.com/MiletaA/varsamel/releases) preuzmite **`varsamel-models.zip`** (1,08 GB) i raspakujte ga u fasciklu `varsamel`, tako da se fascikla `models/` pojavi pored datoteke `translate.py`.

```bash
python translate.py "The meeting with the mayor starts tomorrow at 10 o'clock."
```

```
latin    Sastanak sa gradonačelnikom počinje sutra u 10 časova.
cyrillic Састанак са градоначелником почиње сутра у 10 часова.
```

| Opcija | Značenje |
| --- | --- |
| `--script latin` ili `--script cyrillic` | Samo jedno pismo (podrazumevano oba) |
| `--model varsamel` | Učitelj i mali model zajedno: najbolji rezultati, potrebna je grafička kartica (podrazumevano) |
| `--model teacher` | Najbolji pojedinačni model; radi i na procesoru |
| `--model small` | Najbrži model |
| `--cpu` | Rad na procesoru čak i kada postoji grafička kartica |

Pokrenite `python translate.py` bez teksta da biste nalepili cele pasuse; prazan red pokreće prevod. Tekstualna datoteka radi na isti način: `python translate.py --model teacher < poglavlje.txt`.

### Iz Pythona

```python
from varsamel import Translator

translator = Translator('models', model='teacher')
translator.translate('Sublimation of the instincts lends an aid in this.')
translator.translate('Remove profile “%s”', script='cyrillic')
```

Tekst se deli na rečenice, i svaka rečenica se prevodi posebno.

### Modeli

Sva tri koriste isti rečnik od 32.000 delova reči. Brzina je merena na laptopu sa grafičkom karticom NVIDIA RTX 5060 Laptop i procesorom AMD Ryzen 7 260, uz pretragu sa četiri snopa (beam search).

| Model | Parametri | Preuzimanje | Grafička kartica, rečenica u sekundi | Procesor, sekundi po rečenici | FLORES-200 chrF++ |
| --- | ---: | ---: | ---: | ---: | ---: |
| `varsamel` (učitelj 0,8 + mali 0,2) | 271 M | oba | 5,8 | ne preporučuje se | **61,97** |
| `teacher` (učitelj) | 210 M | 837 MB | 41,6 | 1,9 | 61,58 |
| `small` (mali) | 61 M | 242 MB | 81,5 | 0,8 | 61,29 |

`varsamel` kombinuje dva modela kod svake reči: oba predlažu sledeći deo reči, a njihove logaritamske verovatnoće se usrednjavaju sa težinama 0,8 i 0,2 pre nego što se pretraga nastavi.

---

## Rezultati

Svi sistemi su prevodili iste engleske rečenice, a svi prevodi su ocenjeni istim kodom: **chrF++** (sacreBLEU 2.5.1, red znakova 6, red reči 2). Srpski tekst se pre ocenjivanja prebacuje u latinicu na obe strane, tako da se sistemi koji pišu latinicom i ćirilicom porede pošteno. Intervali od 95% dobijeni su uparenim butstrepom (bootstrap) koji ponovo uzorkuje cele dokumente (1.000 ponavljanja). Ako interval obuhvata nulu, razlika može biti slučajna. Svi brojevi su u [`results/benchmarks.json`](results/benchmarks.json).

### FLORES-200 (devtest, 1.012 rečenica iz Vikivesti, Vikivodiča i Vikiknjiga)

| Sistem | Parametri | chrF++ | Varsamel minus sistem, interval 95% |
| --- | ---: | ---: | --- |
| **Varsamel** | 271 M | **61,97** | – |
| Mozilla Firefox Translations | 31 M | 61,59 | +0,38 (−0,08 do +0,83): izjednačeno |
| Varsamel učitelj | 210 M | 61,58 | |
| Varsamel mali | 61 M | 61,29 | |
| Meta NLLB-200 (mešavina eksperata) | 54.500 M | 60,14 | +1,83 (+1,07 do +2,61): Varsamel je bolji |
| Stari EBL (OPUS-MT + EBL dodatni trening) | 77 M | 59,53 | +2,44 (+1,90 do +2,94): Varsamel je bolji |
| Helsinki-NLP OPUS-MT `opus-mt-tc-base-en-sh` | 74 M | 57,86 | +4,10 (+3,47 do +4,74): Varsamel je bolji |
| Google MADLAD-400 | 3.000 M | 57,23 | +4,74 (+3,95 do +5,53): Varsamel je bolji |

**Prevod na ćirilicu, ocenjen na ćirilici:** Varsamel 61,05, učitelj 60,52, mali 60,46. Metin NLLB-200 postiže 59,70.

Brojevi za NLLB-200 potiču iz Metinih zvaničnih FLORES prevoda. Pre ocenjivanja Varsamela, skripta za testiranje je ponovo ocenila sačuvane prevode svih ostalih sistema i tačno dobila svaki ranije objavljeni broj.

### EBL javni test (1.753 engleske rečenice iz deset oblasti)

| Oblast | Rečenica | Stari EBL | **Varsamel** | Razlika, interval 95% |
| --- | ---: | ---: | ---: | --- |
| Sve | 1.753 | 60,05 | **63,05** | +2,99 (+2,51 do +3,49) |
| FLORES-200 | 1.012 | 59,53 | **61,97** | +2,44 (+1,90 do +2,94) |
| Opšti tekst sa veba | 300 | 64,54 | **67,46** | +2,91 (+1,66 do +4,22) |
| Lokalizacija softvera | 192 | 47,07 | **53,12** | +6,05 (+4,64 do +8,57) |
| Vesti | 50 | 60,15 | 59,94 | −0,21 (−2,51 do +2,19): izjednačeno |
| Javna uprava | 46 | 56,61 | **64,00** | +7,38 (+4,51 do +8,69) |
| Opštinski dokumenti | 39 | 57,64 | **62,84** | +5,20 (+2,27 do +8,73) |
| Javne informacije | 32 | 67,78 | **72,64** | +4,86 (+1,23 do +8,78) |
| Regionalne javne usluge | 32 | 64,92 | **72,24** | +7,33 (+4,18 do +10,31) |
| Inženjerstvo i poslovanje | 32 | 61,36 | 63,16 | +1,80 (−0,70 do +4,20): izjednačeno |
| Javne nabavke | 18 | 66,84 | **74,85** | +8,01 (+4,83 do +11,35) |

### Softverske poruke sa oznakama

Ovo je 240 poruka iz 16 programa (120 latinicom, 120 ćirilicom). Ti programi su u celini izostavljeni iz treninga. Poruka se računa kao tačna samo ako je svaka oznaka sačuvana tačno, i to redom kojim mora da stoji.

| | Sačuvane oznake, latinica | Sačuvane oznake, ćirilica | chrF++, latinica | chrF++, ćirilica |
| --- | ---: | ---: | ---: | ---: |
| Stari EBL | 119 / 120 | 120 / 120 | 56,30 | 58,79 |
| **Varsamel** | **120 / 120** | **120 / 120** | **63,13** | **63,88** |

### Knjige, idiomi i književnost

| Test | Šta je mereno | Stari EBL | Firefox | Varsamel učitelj | **Varsamel** |
| --- | --- | ---: | ---: | ---: | ---: |
| 20 rečenica iz Frojdove *Nelagodnosti u kulturi* i Elijadeovog *Svetog i profanog* | Ključno značenje potpuno sačuvano | 6 | 8 | 11 | **14** |
| 42 rečenice sa izrazima „at bottom“, „province“ i „solution of continuity“ u doslovnom i prenesenom smislu | Nameravano značenje | **28** | 18 | 20 | 20 |
| 104 rečenice iz kratkih priča i srpskih narodnih bajki | chrF++ prema srpskim referencama | 44,26 | 43,35 | 44,51 | **44,57** |

- **Knjige:** Varsamel je bio bolji od Starog EBL-a u 10 od 20 rečenica, a lošiji u 2 (test znakova p = 0,039). U odnosu na Firefox bio je bolji u 6, a lošiji ni u jednoj (p = 0,031).
- **Idiomi:** Stari EBL je jasno bolji. Varsamel ove izraze uglavnom prevodi doslovno (vidi [Ograničenja](#ograničenja)).
- **Književnost:** nijedna razlika u ovom redu nije statistički jasna. Na narodnim bajkama Stari EBL ima bolji rezultat: njihove reference su originali Vuka Karadžića iz 19. veka, pisani ijekavicom.
- **Reference:** 36 od 104 reference za književnost napisao je AI asistent. Ostalih 68 napisali su ljudi: to su prevodi priča LIDA i originali Vuka Karadžića.
- **Kako su ocenjene knjige i idiomi:** prevode je ocenio Claude, AI ocenjivač, prema unapred napisanim kriterijumima. Imena sistema bila su skrivena dok sve ocene nisu bile zapisane. Ovo nije nezavisna ljudska ocena.

### Kako je obezbeđeno pošteno testiranje

- **Nijedna test rečenica u treningu:** svaka test rečenica (FLORES-200 dev i devtest, 1.753 rečenice, sve razvojne i test datoteke) uklonjena je iz podataka za trening. Par je uklonjen ako se bilo koja strana tačno poklapa sa test rečenicom, ili ako njegov engleski deo deli deset uzastopnih reči sa nekom od njih. Završna provera svih 12,7 miliona parova za trening nije našla nijedno tačno poklapanje.
- **Izbori napravljeni na razvojnim podacima:** najbolje kontrolne tačke, odnos 0,8/0,2 i provera oznaka izabrani su samo na razvojnim podacima: FLORES-200 dev i 100 softverskih poruka iz pet drugih programa. Svaki test skup pokrenut je jednom, na kraju.

---

## Kako je napravljen

### Podaci za trening

Podaci su prikupljeni iz javnih paralelnih korpusa, iz pažljivo odabranih skupova ranijeg EBL prevodioca i iz stručnih glosara i rečnika. Zatim su filtrirani:

1. **Samo srpski:** uklonjeni su parovi čiji srpski deo nije standardni ekavski srpski, ili uopšte nije srpski.
2. **Zaštita testova i duplikati:** test rečenice su uklonjene kako je opisano gore, a duplikati su izbačeni pomoću 64-bitnih otisaka.
3. **Provera značenja:** svaki par sa veba ocenjen je prema tome koliko se njegov srpski deo slaže sa engleskim, merenjem prosečne logaritamske verovatnoće u modelu OPUS-MT engleski→srpski. Par je zadržan samo ako je ocenjen bar kao najslabija desetina ručno odabranih parova. OPUS-MT je služio samo kao ovaj filter; Varsamel ne sadrži nijednu njegovu težinu.
4. **Prag poravnanja:** od CCMatrix parova se dodatno tražila ocena poravnanja (LASER) od 1,08 ili više.
5. **Ravnoteža pisama:** deo ćiriličnih parova (32,7%) preslovljen je u latinicu, što je u srpskom tačno, tako da svako pismo čini oko polovine podataka.

| Izvor | Zadržano parova |
| --- | ---: |
| HPLT v3 | 6.477.233 |
| CCMatrix | 4.935.016 |
| SETIMES, Tatoeba i MaCoCu (raniji EBL skup) | 699.061 |
| WikiMatrix | 251.989 |
| GoURMET | 208.952 |
| Wikimedia | 119.069 |
| EBL odabrani skupovi (uprava, opštine, radovi, Global Voices, primeri iz rečnika, književnost) | 26.501 |
| Stručni glosari i rečnici | 10.001 |
| Naslovi radova PaSaz | 7.030 |
| **Ukupno** | **12.734.852** |

Za oznake je napravljeno 300.000 kopija opštih parova u kojima je broj koji se javlja na obe strane zamenjen softverskom oznakom (printf, Qt, imenovanom, u vitičastim zagradama ili u stilu ljuske). Dodatno je uključeno 4.600 softverskih poruka iz GNU, GNOME, KDE i Django kataloga na latinici, i 4.488 njih u ćiriličnim prevodima samih kataloga.

### Rečnik i arhitektura

- **Rečnik:** SentencePiece unigram rečnik od 32.000 delova reči, sa rezervnim kodiranjem bajtova, naučen iz jednakih delova engleskog, srpske latinice i srpske ćirilice. Sadrži dve oznake pisma, `>>srp_Latn<<` i `>>srp_Cyrl<<`. Engleski ulaz počinje oznakom pisma kojim treba pisati.
- **Arhitektura:** Transformer koder–dekoderi u Marian obliku biblioteke Hugging Face `transformers`, sa zajedničkim ugrađivanjima (embeddings) i sinusnim pozicijama.

| | Slojevi (koder + dekoder) | Širina | Glave pažnje | Unapredni sloj | Parametri |
| --- | --- | ---: | ---: | ---: | ---: |
| mali | 6 + 6 | 512 | 8 | 2.048 | 61.046.784 |
| učitelj | 6 + 6 | 1.024 | 16 | 4.096 | 210.173.952 |

### Trening

Oba modela su trenirana od slučajnih težina na jednoj kartici NVIDIA H100. Korišćeno je izglađivanje oznaka 0,1, AdamW, bf16 aritmetika i stopa učenja koja opada sa kvadratnim korenom broja koraka, uz oko 24.000 srpskih delova reči po koraku.

- **mali:** 200.000 koraka sa najvećom stopom učenja 7·10⁻⁴, za 4,3 sata (oko 12 prolaza kroz podatke). Najbolja kontrolna tačka na FLORES-200 dev bila je na koraku 190.000. Zatim je treniran još 8.000 koraka, sa stopom učenja 2·10⁻⁴, na 3,4 miliona parova pomešanih sa podacima za oznake i softver.
- **učitelj:** treniran od početka na svim podacima plus podacima za oznake i softver (13,3 miliona parova). Prošao je 170.750 koraka sa najvećom stopom učenja 5·10⁻⁴, do ograničenja od šest sati; najbolja kontrolna tačka je na koraku 170.000.
- **varsamel:** odnos 0,8 / 0,2 izabran je na FLORES-200 dev. Prosek dva pisma porastao je sa 61,60 (samo učitelj) na 62,00.

Ceo trening je trajao oko 10,5 sati na H100, za 47,55 dolara kredita u oblaku.

### Oznake

Trening je naučio modele da kopiraju oznake. Tokom prevođenja mala provera (`varsamel.py`) dodatno pregleda kandidate pretrage. Uzima prvi koji čuva sve oznake, ili vraća tačne oznake kada se oštećene i nedostajuće poklapaju jedna na jednu. Na 240 test poruka istrenirani modeli su sami sačuvali svaku oznaku, i provera nije morala ništa da menja.

---

## Ograničenja

- **Preneseni idiomi:** izrazi kao *at bottom* (u suštini), *within our province* (u okviru naše nadležnosti) i *a solution of continuity* (prekid) često se prevode doslovno.
- **Rečenicu po rečenicu:** svaka rečenica se prevodi bez susednih, pa rod ili referenca koja zavisi od prethodne rečenice mogu biti pogrešni.
- **Veoma duge rečenice:** jedna rečenica duža od oko 250 delova reči (otprilike 150 reči) se skraćuje.
- **Stari tekstovi:** arhaični i dijalekatski tekstovi, kao narodne bajke iz 19. veka, prevode se na savremeni standardni srpski.
- **Brzina:** `varsamel` kombinuje dva modela i oko sedam puta je sporiji od modela `teacher`. Na procesoru ili za velike količine teksta koristite `teacher` ili `small`.
- **Provera:** kao i svaki mašinski prevod, može dati tečnu rečenicu pogrešnog značenja. Pregledajte prevod pre nego što ga upotrebite za nešto važno.

## O EBL-u

EBL je aplikacija za učenje jezika čitanjem i karticama. Varsamel zamenjuje raniji prevodilac aplikacije, Helsinki-NLP OPUS-MT sa EBL dodatnim treningom (gore nazvan *Stari EBL*).

## Zasluge

- **FLORES-200:** Meta AI, CC BY-SA 4.0. Prevodi NLLB-200 su Metini zvanični FLORES-200 prevodi.
- **Sistemi u poređenju:** Helsinki-NLP OPUS-MT (CC BY 4.0); Mozilla Firefox Translations; Google MADLAD-400.
- **Korpusi za trening** (licence zbirki; prava na pojedinačne tekstove sa veba se razlikuju):
  - HPLT, MaCoCu i GoURMET: CC0
  - CCMatrix: ODC-By
  - WikiMatrix, Wikimedia i SETIMES: CC BY-SA
  - Tatoeba: CC BY 2.0 FR
  - Naslovi radova PaSaz: CC BY 4.0
  - Global Voices: pod sopstvenim uslovima
- **Katalozi softverskih poruka:** GNU, GNOME, KDE i Django, pod svojim licencama slobodnog softvera.
- **Stručni glosari i rečnici:** korišćeni uz prava vlasnika projekta.

## Licenca

- **Kod** (`varsamel.py`, `translate.py`): [MIT](LICENSE).
- **Modeli** (`varsamel-models.zip`): [CC BY-SA 4.0](LICENSE-MODEL.md). Smete da ih koristite, delite i menjate, i u komercijalne svrhe, ako navedete „Varsamel by MiletaA“ i izmenjene modele objavite pod istom licencom.
