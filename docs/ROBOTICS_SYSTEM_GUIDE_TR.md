# ROS 2 Jazzy ve Gazebo Harmonic ile Otonom Küp İtme Sistemi

Bu rehber, bu depodaki otonom robot yazılımını yalnızca nasıl çalıştıracağınızı değil, **neden bu şekilde kurulduğunu, her bileşenin hangi veriyi ürettiğini ve bileşenlerin birlikte nasıl çalıştığını** öğretmek için yazılmıştır. ROS 2, Gazebo, LiDAR, TF, SLAM, AMCL, Nav2, kamera geometrisi, görev denetimi, güvenli hız kontrolü ve bağımsız değerlendirme tek bir uçtan uca örnek üzerinden anlatılır.

> **Kapsam ve sürüm notu:** Açıklamalar bu depodaki ROS 2 Jazzy + Gazebo Harmonic yapılandırmasına göredir. Başka ROS/Gazebo sürümlerinde paket adları, varsayılanlar veya parametreler farklı olabilir. Depo içindeki kabul kayıtları tarihli kanıttır; bu rehberdeki açıklama onları yeni bir çalışma sonucu olarak sunmaz.

## Bu rehberi nasıl kullanmalı?

İlk kez ROS kullananlar için bölümleri sırayla okuyun. Kod tabanına aşina olanlar doğrudan [veri akışı](#7-sistemin-canlı-veri-akışı), [görev algoritması](#14-mission-görev-denetleyicisi) ve [arıza ayıklama](#21-ariza-ayiklama-rehberi) bölümlerine geçebilir. Metinde verilen dosya yolları depo köküne göredir; bağlantılar ilgili kaynak dosyaya gider.

Bir ifadeyi değerlendirirken kanıt sırası şöyledir:

1. Yarışın resmi ölçüleri ve kuralları için [ödev PDF'i](../ISTUN_CSE412_BYM412_Simulation_Competition_EN.pdf).
2. Davranışın kaynak koddaki karşılığı için bağlı ROS paketi ve testler.
3. Bir kabul kapısının gerçekten geçilip geçilmediği için [kabul kriterleri](ACCEPTANCE_CRITERIA.md), [geliştirme durumu](STATUS.md) ve ilişkilendirilmiş günlük/sonuç dosyaları.
4. Genel kavramlar için bu rehberin sonundaki resmi ROS, Gazebo, Nav2, SLAM Toolbox ve OpenCV belgeleri.

Bu ayrım önemlidir: bir testin belgelenmiş PASS sonucu, o testin bu rehber okunurken yeniden çalıştırıldığı anlamına gelmez.

---

## 1. Projenin problemi ve resmi sınırlar

Amaç, bir diferansiyel sürüşlü mobil robotun sabit Gazebo arenasını LiDAR ile haritalaması, kaydedilmiş haritada kendini konumlandırması, RGB kamera ile renkli küpleri algılaması ve her küpü eşleşen hedef alanına **tamamen otonom** biçimde itmesidir. Resmi görev, başlangıç ve yerleşim değişmeyen simülasyon ortamında yürütülür; görev başladıktan sonra elle sürüş, robotu veya küpleri taşıma ve yazılımı değiştirme yasaktır.

| Özellik | Resmi değer / bu depodaki uygulama |
|---|---|
| Arena | 6 m × 4 m; arena merkezi dünya koordinatlarında (0, 0) |
| Robot başlangıcı | Arena koordinatlarında (-2.4, -1.4), yön +X, yaw 0 |
| Kırmızı küp | (-1.6, 1.2), kenar 0.18 m |
| Yeşil küp | (-1.6, 0), kenar 0.18 m |
| Mavi küp | (-1.6, -1.2), kenar 0.18 m |
| Hedef merkezleri | Hepsi x=2.35; kırmızı y=1.2, yeşil y=0, mavi y=-1.2 |
| Hedef alanı | 0.60 m × 0.60 m |
| Duvarlar | Kalınlık 0.10 m, yükseklik 0.50 m |
| Robot sürüşü | İki motorlu teker, bir pasif döner caster |
| LiDAR | 2B tarayıcı; tarama düzlemi yerden 0.25 m |
| Kamera | Öne bakan 640 × 480 RGB kamera |
| Manipülatör | Hareketli kol yok; sabit ve pasif pusher |
| Hız üst sınırı | 0.8 m/s doğrusal, 1.5 rad/s açısal |
| Süre | En fazla 480 saniye |
| Kullanılan yazılım yığını | Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic |

Arena içinde iki iç duvar hattı ve bunların geçiş açıklıkları vardır. İç duvarların merkez çizgileri x=-0.35 m ve x=0.90 m'dedir; fiziksel yüzleri ve açıklıklar arasındaki mesafe rota planlamayı etkiler. Resmi iç sınır yüzleri x=±3 m ile y=±2 m'dir. `competition.sdf` içindeki dış duvar merkezleri duvar kalınlığını da içerir: x=±3.05 m ve y=±2.05 m. Bu nedenle “arena sınırı” derken duvarın merkezini değil, iç yüzünü kastetmek gerekir.

Robot koordinat sistemi için ROS'un sağ elli SI kuralı kullanılır: x ileri, y sol, z yukarı; açılar radyandır. Bu koordinat konvansiyonu [REP-103](https://www.ros.org/reps/rep-0103.html)'te tanımlanır.

---

## 2. Büyük resim: robot uygulaması ve test sistemi

En önemli mimari ilke, **uygulamanın sensör ve kontrol zinciriyle test değerlendiricisinin ground-truth zincirinin ayrılmasıdır**.

- Uygulama tarafı: Gazebo'nun simüle ettiği kamera/LiDAR/odometri verisini ROS 2 üzerinden alır. Küp konumunu kamera görüntüsünden çıkarır. Robot pozunu TF/odometriden izler. Nav2 ve görev kontrolcüsü hareket kararı verir.
- Bağımsız değerlendirme tarafı: Ayrı bir test prosesi Gazebo model pozlarını okuyup başlangıç konumunu, duvar açıklığını ve teslim ölçütünü kontrol eder. Bu ölçümler kontrol düğümlerine geri beslenmez.

```mermaid
flowchart LR
  subgraph Gazebo["Gazebo Harmonic: dünya ve fizik"]
    W["competition.sdf<br/>arena + targets + cubes"]
    R["Robot modeli<br/>Xacro → Gazebo DiffDrive"]
    S["LiDAR + RGB camera<br/>odometry + simulation clock"]
    W --> R
    R --> S
  end

  subgraph ROS["ROS 2 Jazzy uygulama ağı"]
    B["ros_gz_bridge"]
    TF["robot_state_publisher<br/>+ odometry TF"]
    SLAM["SLAM Toolbox<br/>(mapping oturumu)"]
    MAP["competition.pgm/yaml"]
    AMCL["Map Server + AMCL<br/>(mission oturumu)"]
    NAV["Nav2<br/>planner + controller + BT"]
    V["cube_vision<br/>image → CubeObservation"]
    M["cube_mission<br/>survey → approach → push"]
    MX["command_mux"]
    G["velocity_guard"]
    B --> SLAM
    B --> AMCL
    B --> V
    TF --> SLAM
    TF --> AMCL
    TF --> V
    SLAM --> MAP
    MAP --> AMCL
    AMCL --> NAV
    V --> M
    M --> NAV
    NAV --> MX
    M --> MX
    MX --> G
  end

  B <--> S
  G --> R
  subgraph Test["Test-only bağımsız evaluator"]
    T["Gazebo pose probe<br/>+ ROS mission telemetry"]
    SCORE["score, trajectory,<br/>events, summary"]
    T --> SCORE
  end
  W -. world pose .-> T
```

Şema kavramsal veri sahipliğini gösterir; her kutu tek işletim sistemi prosesi olmak zorunda değildir. Bu depoda düğümlerin çoğu ayrı ROS prosesi olarak launch edilir.

---

## 3. Depo yapısı: hangi kod nerede?

`ros2_ws` bir ROS 2 çalışma alanıdır. `src` altındaki altı dizinin her biri bir ROS paketi; `package.xml` bağımlılıkları, `CMakeLists.txt` kurulum kurallarını bildirir. `colcon build` bu paketleri bağımlılık sırasına göre oluşturur.

| Yol | Rol ve önemli içerik |
|---|---|
| [`ros2_ws/src/pushing_description`](../ros2_ws/src/pushing_description/package.xml) | Robotun URDF/Xacro modeli. Ana model: [`pusher.urdf.xacro`](../ros2_ws/src/pushing_description/urdf/pusher.urdf.xacro). |
| [`ros2_ws/src/pushing_simulation`](../ros2_ws/src/pushing_simulation/package.xml) | Arena, fizik, Gazebo sensörleri, bridge eşlemesi ve hız guard'ı. |
| [`competition.sdf`](../ros2_ws/src/pushing_simulation/worlds/competition.sdf) | Duvarlar, zemin, renkli hedefler/küpler, fizik adımı, ışık ve Gazebo sistemleri. |
| [`bridge.yaml`](../ros2_ws/src/pushing_simulation/config/bridge.yaml) | Gazebo Transport ↔ ROS 2 topic ve mesaj tipi eşlemesi. |
| [`velocity_guard`](../ros2_ws/src/pushing_simulation/scripts/velocity_guard) | Sürüş komutuna limit/timeout uygular. |
| [`ros2_ws/src/pushing_navigation`](../ros2_ws/src/pushing_navigation/package.xml) | SLAM/Nav2 ayarları, kaydedilmiş harita, keşif düğümü ve RViz konfigürasyonu. |
| [`slam.yaml`](../ros2_ws/src/pushing_navigation/config/slam.yaml) | SLAM Toolbox girdileri ve pose-graph ayarları. |
| [`nav2.yaml`](../ros2_ws/src/pushing_navigation/config/nav2.yaml) | AMCL, planner, controller, costmap ve davranış parametreleri. |
| [`competition.yaml`](../ros2_ws/src/pushing_navigation/maps/competition.yaml) | Harita görüntüsü, çözünürlük ve harita orijini metaverisi. |
| [`explore_arena`](../ros2_ws/src/pushing_navigation/scripts/explore_arena) | SLAM TF'ine göre sınırlandırılmış waypoint survey'i ve iz kaydı. |
| [`ros2_ws/src/pushing_perception`](../ros2_ws/src/pushing_perception/package.xml) | Kamera algılayıcısı ve özel ROS mesajı. |
| [`CubeObservation.msg`](../ros2_ws/src/pushing_perception/msg/CubeObservation.msg) | Kameradan elde edilen renk, map konumu, tabana göre konum, güven ve yaw verisi. |
| [`vision.py`](../ros2_ws/src/pushing_perception/pushing_perception_core/vision.py) | HSV eşikleri, kontur filtreleme, perspektif izdüşümü ve küp siluetine geometrik uydurma. |
| [`cube_vision`](../ros2_ws/src/pushing_perception/scripts/cube_vision) | Kamera/CameraInfo/TF aboneliği; filtrelenmiş gözlemleri ve RViz/debug çıktısını yayınlar. |
| [`ros2_ws/src/pushing_mission`](../ros2_ws/src/pushing_mission/package.xml) | Otonom görev, arena geometrisi, komut çoklayıcı ve durum olayları. |
| [`cube_mission`](../ros2_ws/src/pushing_mission/scripts/cube_mission) | 600 satır civarı görev durumu, Nav2 action istemcisi, itme/geri çekilme ve güvenli duruş. |
| [`arena.py`](../ros2_ws/src/pushing_mission/pushing_mission_core/arena.py) | Arena koordinatları, hedefler, duvar poligonları, robot footprint'i ve güvenli yaklaşım hesabı. |
| [`command_mux`](../ros2_ws/src/pushing_mission/scripts/command_mux) | Nav2 ve doğrudan itme kaynağından yalnızca seçili olanın hızını geçirir. |
| [`ros2_ws/src/pushing_bringup`](../ros2_ws/src/pushing_bringup/package.xml) | Simulator, mapping, navigation ve competition launch girişleri. |
| [`tests`](../tests) | Birim/statik test, ROS entegrasyon testleri, arıza enjeksiyonu ve bağımsız evaluator. |
| [`scripts/project`](../scripts/project) | Docker/native seçimli proje CLI'si ve proje container'ı yönetimi. |
| [`docs`](.) | Gereksinimler, mimari, kabul kriterleri, test ve teslim kanıtı. |
| [`artifacts`](../artifacts) | Tarihli loglar, ölçümler, haritalar, ekran görüntüleri ve koşu sonuçları. |
| [`submission`](../submission/README.md) | Akademik rapor/sunum/video teslim akışı ve arşiv bilgisi. |

### Paket kurulum dosyalarını okuma

- `package.xml` içinde `exec_depend`, çalışma zamanında gereken ROS paketini belirtir; `buildtool_depend` derleme aracını, `member_of_group` ise özel mesaj üreten ROS arayüz paketleri gibi gruplamaları bildirir.
- `CMakeLists.txt` hangi dizinlerin `share/<package>` altına kurulduğunu, hangi Python çalıştırılabilirlerinin `lib/<package>` altına kurulacağını tanımlar.
- `ament_cmake` paket derleme/kurulum entegrasyonudur. Buradaki Python düğümleri yine `rclpy` ile ROS node oluşturur; CMake kullanımı düğümlerin C++ olduğu anlamına gelmez.
- `rosidl_generate_interfaces` `CubeObservation.msg` dosyasından tipli ROS mesaj kodunu üretir. Başka paketin bu tipi kullanabilmesi için paket bağımlılığı ve build edilmiş workspace gerekir.
- `install/`, `build/` ve `log/` colcon çıktılarıdır; kaynak doğruluğunun yerine geçmez. Bu projede `--symlink-install` kullanılması kurulu dosyaların kaynak ağaçtaki güncel dosyalara symlink olabilmesini sağlar.

---

## 4. ROS 2 ekosisteminin temel kavramları

### ROS 2 nedir?

ROS 2, robot uygulaması yazmak için kullanılan açık kaynaklı **middleware ve araçlar ekosistemidir**; tek başına işletim sistemi değildir. Uygulama kodu, robot haberleşme tipleri, düğüm yaşam döngüsü, launch, parametreler, kayıt/inceleme araçları ve dağıtık mesajlaşma katmanını sağlar. Bu projede Python düğümleri `rclpy` istemci kütüphanesini kullanır.

ROS 2 süreçleri çoğunlukla DDS tabanlı bir RMW (ROS Middleware) uygulamasıyla keşfedilip mesajlaşır. Burada `RMW_IMPLEMENTATION=rmw_fastrtps_cpp` seçilir. DDS, ROS topic adı ve mesaj semantiğinin kendisi değildir; bunların altındaki dağıtık taşımadır. Domain ID farklı ROS graph'larını ayırır. Proje `ROS_DOMAIN_ID=74` ile aynı hosttaki rastgele başka ROS uygulamalarına karışma olasılığını azaltır; `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` keşfi yerel makineyle sınırlar.

Gazebo'nun kendi **Gazebo Transport** ağı da vardır. ROS 2 ile Gazebo arasında otomatik ortak bir topic alanı yoktur; `ros_gz_bridge` mesajları iki tip sistemi arasında çevirir. Gazebo partition `istun_object_pushing_412`, Gazebo Transport tarafındaki ad alanını ayırır.

### Node, topic, message, service, action

| ROS terimi | Ne işe yarar? | Bu projedeki örnek |
|---|---|---|
| **Node (düğüm)** | Tek sorumluluklu ROS program bileşeni. Bir süreç bir veya daha fazla node içerebilir. | `cube_vision`, `cube_mission`, `velocity_guard`. |
| **Topic** | Sürekli/asenkron publish-subscribe veri akışı. Üretici tüketiciyi bilmek zorunda değildir. | `/scan`, `/odom`, `/camera/image_raw`, `/tf`. |
| **Message/interface** | Topic/service/action verisinin tipli şeması. | `sensor_msgs/msg/LaserScan`, özel `pushing_perception/msg/CubeObservation`. |
| **Publisher / subscriber** | Topic'e mesaj yayımlayan / onu alan uç. | `cube_vision` gözlem yayınlar; mission abonedir. |
| **Service** | Kısa istek-cevap çağrısı; istemci yanıtı bekler. | `/pushing/start` servisi görevin READY durumunda başlamasını ister. |
| **Action** | Uzun süren, geri bildirimi ve iptali olan işlem. | `/navigate_to_pose` robotu bir hedef poza götürür. |
| **Parameter** | Belirli bir düğümün yapılandırma değeri. | AMCL başlangıç pozu, mission sıra/süre parametreleri. |
| **Launch** | Birden çok node/süreç ve argümanı başlatma tarifi. | `competition.launch.py` bütün yarış sistemini kurar. |

Topic kullanımı, sensör verisini bir kere alıp işlemeyi veya çok sayıda tüketiciye dağıtmayı kolaylaştırır. Servis hızlı eylem/yanıt içindir; uzun işlerde istemcinin bloke kalması veya iptal gereksinimi olacağından action daha uygundur. Nav2'nin hedef navigasyonu bu nedenle service değil action'dır.

### QoS: mesajın nasıl taşındığı

**QoS (Quality of Service)** geçmiş derinliği, güvenilirlik ve dayanıklılık gibi mesajlaşma kurallarını belirler. Bu konfigürasyonda önemli örnekler:

- Kamera/LiDAR gibi sensörler için `qos_profile_sensor_data`: geç gelen eski paketi tutmaktansa güncel örneği hızlı almak önemlidir; sensör profili genellikle best-effort ve sığ kuyruk kullanır.
- `/pushing/mission_status` ve costmap maskeleri için `TRANSIENT_LOCAL`: son yayın, sonradan bağlanan aboneye de ulaşabilsin. ROS 1'deki “latched” yayına benzer.
- `/clock` için bridge YAML'de `CLOCK` profili kullanılır.
- QoS uyumsuzsa topic listesinde topic görünse bile uçlar mesaj alamayabilir. Özellikle reliability ve durability profilleri kontrol edilmelidir.

ROS 2'nin topic, service, action, QoS ve parametre kavramlarının resmi açıklamaları kaynakçada verilmiştir.

### Executor ve callback

`rclpy.spin(node)` bir executor'ı çalıştırarak node'un abonelik, zamanlayıcı, servis ve action callback'lerini yürütür. Callback, yeni bir sensör mesajı veya timer olayı gibi bir olay geldiğinde çalışan fonksiyondur. Projedeki mission düğümü bazı yardımcı bekleme döngülerinde `rclpy.spin_once` çağırarak beklerken callback'lere de zaman verir; sadece `sleep` ile beklemek ROS mesajlarını işlemeyi durdurabilir.

### Lifecycle node ve hazır olma

Nav2 bileşenleri yaşam döngüsü (lifecycle) düğümleridir: configure, activate, deactivate, cleanup gibi kontrollü durumları vardır. Harita yüklenmeden veya costmap kurmadan controller'ın aktif olduğunu varsaymak yarış/başlangıç hatası yaratır. Navigation launch lifecycle manager'ı `autostart` ile kullanır; mission `bt_navigator` aktif olana ve sensor/TF/map/action server hazır olana kadar READY ilan etmez.

### Parametre ve launch argümanı

Parametre, node'un çalışma davranışını konfigüre eder. Launch argümanı launch dosyasına dışarıdan değer taşır; launch dosyası bunu node parametresine veya başka launch dosyasına aktarabilir. Örnek: `gui:=true` launch argümanı, `order:=green,red,blue` mission sırası, `use_sim_time:=true` ise ROS saat kaynağıdır.

---

## 5. Zaman: simülasyon saati ve duvar saati

Gazebo `/clock` yayınlar; bridge bunu ROS'a aktarır. Simülasyonla senkronize node'larda `use_sim_time: true` olduğunda `node.get_clock()` simülasyon saatini kullanır. Bu saat pause edildiğinde ilerlemez; simülasyon tick oranı wall-clock hızından farklı olabilir.

- **Simulation time (sim zamanı):** fizik dünyasının ilerlettiği zaman. Küp hareketi, ROS sim mesaj damgası ve 480 saniyelik yarış bütçesi bununla ilişkilidir.
- **Wall time (duvar saati):** gerçek geçen takvim süresi. Simülasyon yavaşlarsa veya donarsa sim süresi ilerlemeyebilir.
- **Monotonic time:** sistem saati geri/ileri ayarlansa dahi tek yönde ilerleyen sayaç; yerel timeout ölçümü için uygundur.
- **Message timestamp:** sensörün yakalandığı/üretildiği an. Görüntüyü o anki TF ile dönüştürmek için kullanılır; callback'in çalıştığı andaki “şimdi” ile aynı olmayabilir.

Bu yüzden kod, görev bütçesinde sim ve monotonic süreyi birlikte kontrol eder. Buna karşılık startup ve veri bekleme timeout'larının wall time olması gerekir: sim saati hiç başlamadıysa sim zamanına bağlı bekleme sonsuza dek kalabilir. Bu durum gerçek soğuk başlangıçta görülmüş, lifecycle readiness beklemesi wall-clock tabanlı hale getirilmiştir.

---

## 6. Gazebo, SDF, fizik ve robot modeli

### Gazebo'nun görevi

Gazebo Harmonic bu projede fizik integrasyonu, temas, robot modeli ve sanal sensörleri üretir. ROS 2, bu simülasyonu başlatıp verilerine bağlanır. Gazebo GUI yalnızca görselleştirme değildir; server simülasyon durumunu ve fiziği yürütürken GUI sahneyi gösterebilir. Bu projedeki `arena.launch.py` server'ı `gz sim -s` ile başlatır; GUI istenirse ayrı `gz sim -g` süreci olarak eklenir.

### SDF world

SDFormat (SDF), Gazebo dünyasını/varlıklarını tanımlar. [`competition.sdf`](../ros2_ws/src/pushing_simulation/worlds/competition.sdf):

- `<world>` altında fizik, sistem eklentileri, ışık, yer ve modeller tanımlıdır.
- `<model>` bir varlıktır. `<link>` fiziksel gövde/bağlantı; `<visual>` render görüntüsü; `<collision>` fizik çarpışma geometrisidir.
- `<static>true</static>` arena duvarlarının yer değiştirmeyen nesne olduğunu belirtir. Dinamik küplerin kütle/ataleti vardır.
- `<physics>` içinde `max_step_size=0.002` saniye fizik adımı ve `real_time_factor=1.0` hedefi bulunur. Küçük adım temas ve dinamik doğruluğuna yardımcı olur ama daha fazla hesaplama gerektirir. Gerçek simülasyon performansı donanım ve render yüküne bağlıdır.
- `Physics`, `UserCommands`, `SceneBroadcaster` ve `Sensors` eklentileri dünyadaki ilgili Gazebo sistemlerini çalıştırır.
- Her fizik teması sadece görünür mesh ile oluşmaz; collision geometrisi ve yüzey sürtünmesi dinamiği belirler. Renk/material görsel görünümü belirler.

İç duvar segmentlerinin konumu ve fizik boyutları [arena testleri](../tests/test_arena.py) ile, SDF runtime varlıkları da ilgili acceptance testleriyle doğrulanmıştır. Hedef alanları görsel zemin işaretidir; collision hacmi olmak zorunda değildir. Skorlayıcı hedef alanına göre matematiksel yerleşim kontrolü yapar.

### URDF, Xacro, link ve joint

**URDF** robotun link ve joint ilişkisini tarif eder. **Xacro** URDF için değişken, makro ve matematik ifadeleri sağlayarak tekrar eden geometriyi azaltır. [`pusher.urdf.xacro`](../ros2_ws/src/pushing_description/urdf/pusher.urdf.xacro) Xacro'dan URDF metnine genişletilir; `robot_state_publisher` bu model ve eklem durumlarından TF robot bağlantılarını üretir.

- **Link:** rijit gövde, ör. `base_link`, `lidar_link`, `camera_optical_frame`.
- **Joint:** iki link arasındaki ilişki. `fixed` değişmez; `continuous` dönmeye devam edebilen eklemdir.
- **Visual:** RViz/Gazebo'da gösterilen yüzey.
- **Collision:** fizik motorunun temas/engel hesabı için kullandığı geometri. Render mesh'iyle bire bir aynı olmak zorunda değildir.
- **Inertial:** kütle, kütle merkezi ve atalet tensörü. Fizik motorunun hızlanmaya/dönmeye karşı davranışı için gereklidir.
- **Friction (`mu1`, `mu2`):** temas yüzeylerinin kayma direnci. Tekerlek tutunmasını ve küp itme temasını etkiler.

Bu proje `ros2_control` donanım soyutlama katmanını kullanmıyor. Gazebo'nun **DiffDrive system plugin**'i iki tekerlek eklemine doğrudan hız uygular; ROS bridge komut mesajını plugin topic'ine iletir. Bu ayrım önemlidir: projede ROS 2 kontrolör zinciri veya gerçek motor sürücüsü yoktur.

### Robot geometri ve kinematik

Modelde şasi 0.40 × 0.30 × 0.20 m, tekerlek çapı 0.10 m, tekerlek merkezleri arası 0.30 m'dir. Arka caster pasif ve serbest döner; pusher sabit bir collision box'tır. Pusher ucu `base_footprint`'e göre x≈0.270 m'ye uzanır. Robotun navigasyon footprint'i sadece dikdörtgen şasi değildir; pusher çıkıntısı da altı köşeli poligonla temsil edilir.

Diferansiyel sürüşün ideal düzlemsel kinematiği:

`v = r/2 * (ω_R + ω_L)`

`ω = r/L * (ω_R - ω_L)`

Burada `r` tekerlek yarıçapı, `L` tekerlek açıklığı, `ω_L` ve `ω_R` teker açısal hızları, `v` gövdenin doğrusal hızı, `ω` gövde yaw açısal hızıdır. Eşit teker hızları ileri/geri hareket üretir; farkları dönüş üretir. Gazebo gerçek çalışmada temas/sürtünme ve fizik adımı da ekler; bu basit denklemler birebir dinamik simülatör değildir.

Koddaki `base_footprint` yere izdüşürülmüş taban koordinatıdır; `base_link` gövde frame'idir. LiDAR joint'i `base_link`'ten 0.20 m yukarıda, `base_link` ise footprint'ten 0.05 m yukarıdadır; dolayısıyla nominal LiDAR düzlemi zeminden 0.25 m'dedir. Bu sensor height ödev şartıdır. Kamera, `camera_link` ve ROS optical frame dönüşümüyle öne bakar. REP-103'e göre kamera optical frame'de z ileri, x sağ, y aşağıdır.

### Sensor

- **2D LiDAR / GPU LiDAR:** Bir düzlemde açı boyunca mesafe örnekleri üretir; bu projede 720 açı örneği, aralık yaklaşık 0.10–9.0 m, sensör hızı 12 Hz ve az miktarda Gaussian noise tanımlıdır. Çıktı `/scan` olarak `sensor_msgs/msg/LaserScan`'dır. LiDAR yükseklik düzlemi 0.25 m olduğundan 0.18 m küplerin üzerinden geçer; statik duvarı haritalamak için kullanılır, küp algılamak için değil.
- **RGB camera:** 640×480, 15 Hz. Piksel renklerini verir; fiziksel konumu doğrudan vermez. Kamera matrisi (`CameraInfo`) ve TF kalibrasyonuyla piksel/ışın geometriden poz tahmini yapılır.
- **Odometry:** Gazebo DiffDrive'in `/odom` mesajı robotun `odom` frame'ine göre pozu/hızı tahminidir. Kısa vadede süreklidir ama ideal dünyada bile uzun mesafede sürüklenebilir; map'e göre global düzeltme AMCL veya SLAM'den gelir.
- **Joint states:** teker/caster eklem konumları ve hızları gibi bilgileri taşır; RViz robot animasyonu ve durum incelemesinde kullanılır.

---

## 7. Sistemin canlı veri akışı

### Launch giriş noktaları

| Komut modu | Launch dosyası | Ne başlar? |
|---|---|---|
| `arena` | `pushing_simulation/launch/arena.launch.py` | Yalnız Gazebo arena world/server; GUI isteğe bağlı. |
| `simulation` | `pushing_bringup/launch/simulation.launch.py` | Arena + Xacro robot spawn + robot_state_publisher + bridge + velocity_guard. |
| `mapping` | `pushing_bringup/launch/mapping.launch.py` | Simulation + SLAM Toolbox + isteğe bağlı RViz. |
| `navigation` | `pushing_bringup/launch/navigation.launch.py` | Simulation + saved map + AMCL/Nav2 + opsiyonel perception/RViz. |
| `competition` | `pushing_bringup/launch/competition.launch.py` | Navigation'ın mission-özel ayarları + vision + command mux + cube mission. |

`competition.launch.py`, temel `nav2.yaml` dosyasını belleğe alıp bazı alanları görev için değiştirir: pozisyon-only goal checker ve küp keepout filtreleri ekler, geçici bir YAML üretir, navigation launch'ına verir. Böylece temel navigation ayarları ile görev sırasında kullanılan özel yapılandırma ayrılır.

### Önemli ROS topic'leri

| Topic | ROS tipi | Üretici / tüketici | Anlam |
|---|---|---|---|
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo → bridge → sim-time node'lar | Simülasyon zamanı. |
| `/camera/image_raw` | `sensor_msgs/msg/Image` | Gazebo bridge → `cube_vision` | Ham RGB kamera karesi. |
| `/camera/camera_info` | `sensor_msgs/msg/CameraInfo` | Gazebo bridge → `cube_vision` | Kamera iç matrisi, distorsiyon ve boyut. |
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo bridge → SLAM/AMCL/local costmap/mission | 2B tarama mesafeleri. |
| `/odom` | `nav_msgs/msg/Odometry` | Gazebo bridge → Nav2/mission/evaluator | Hız ve yerel robot pozu. |
| `/tf`, `/tf_static` | `tf2_msgs/msg/TFMessage` | Gazebo odometry, SLAM/AMCL, robot_state_publisher | Dinamik/sabit koordinat dönüşümleri. |
| `/joint_states` | `sensor_msgs/msg/JointState` | Gazebo bridge → robot_state_publisher/RViz | Eklem durumu. |
| `/map` | `nav_msgs/msg/OccupancyGrid` | SLAM (mapping) veya Map Server (navigation) | Hücreli harita. |
| `/navigate_to_pose` | `nav2_msgs/action/NavigateToPose` | Mission action client ↔ BT Navigator | Hedefe uzun süreli otonom navigasyon. |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Mux çıktısı → velocity guard | Seçilen sürüş komutu. |
| `/pushing/nav_cmd` | `geometry_msgs/msg/Twist` | Nav2 (yarış remap'i) → mux | Nav2'nin aday hareketi. |
| `/pushing/push_cmd` | `geometry_msgs/msg/Twist` | Mission → mux | Güvenlik denetimli doğrudan itme/hizalama hareketi. |
| `/pushing/drive_owner` | `std_msgs/msg/String` | Mission → mux | `nav`, `push` veya `stop` komut sahipliği ve heartbeat. |
| `/pushing/drive/cmd_vel` | `geometry_msgs/msg/Twist` | Velocity guard → Gazebo bridge | Limit kontrolünden geçmiş nihai sürüş komutu. |
| `/pushing/cube_observation` | `pushing_perception/msg/CubeObservation` | Vision → mission/evaluator | Kamera kaynaklı renkli küp pozu ve güven bilgisi. |
| `/pushing/start` | `std_srvs/srv/Trigger` | CLI/evaluator → mission | Yalnız READY ise zamanlı görevi başlat. |
| `/pushing/mission_status` | `std_msgs/msg/String` | Mission → evaluator/UI | Son görev durumu; geç abone için transient-local. |
| `/pushing/mission_events` | `std_msgs/msg/String` | Mission → evaluator/log | Her PLAN/PUSH/VERIFY/RECOVER vb. olayın JSON kaydı. |
| `/pushing/global_cube_mask`, `/pushing/local_cube_mask` | `nav_msgs/msg/OccupancyGrid` | Mission → Nav2 costmap filter | Algılanan küplerin planlama katmanına aktarımı. |

Gazebo içindeki topic adları ile ROS topic adları farklı olabilir. Örneğin Gazebo `/pusher/lidar` mesajı ROS `/scan` olur; ROS `/pushing/drive/cmd_vel` Gazebo `/model/pusher/cmd_vel`'e gider. Eşleme, mesaj tipleri ve aktarım yönleri [`bridge.yaml`](../ros2_ws/src/pushing_simulation/config/bridge.yaml)'de listelenir.

### Özel `CubeObservation` mesajı

[`CubeObservation.msg`](../ros2_ws/src/pushing_perception/msg/CubeObservation.msg) alanları:

- `header`: gözlemin kaynak görüntü zaman damgası; vision node frame'i `map` olarak ayarlar.
- `color`: `red`, `green` veya `blue`.
- `position`: küp merkezi map frame'inde (metre).
- `base_position`: kamera geometrisinden bulunan küp merkezi robot tabanına göre (metre).
- `confidence`: siluet uydurma güven ölçüsü.
- `yaw`: tahmini yön.

Mesaj, “renk ve dünya pozu” bilgisini tek pakette taşır; zaman damgası algılamanın hangi görüntü/TF anına ait olduğunu belirtir. Mission düşük güvenli, yanlış frame'li, gelecek tarihli veya 0.65 saniyeden eski gözlemleri reddeder. Birim/eksen için her `Point` alanının frame sözleşmesi okunmalıdır; aynı sayı başka frame'de başka fiziksel noktayı anlatır.

---

## 8. Koordinat çerçeveleri ve TF ağacı

**TF2**, koordinat frame'leri arasındaki öteleme/dönmeyi ve dönüşümün zamansal geçmişini tutar. Görüntüdeki bir noktayı küresel haritaya taşımak için “o görüntünün çekildiği zamanda kamera frame'i map'e göre neredeydi?” sorusunu yanıtlar. TF dönüşümleri ağaç şeklindedir; aynı ebeveyn-çocuk kenarına iki yayıncı sahip olmamalıdır.

Bu projedeki temel ağaç:

```text
map
 └── odom
     └── base_footprint
         └── base_link
             ├── left_wheel_link
             ├── right_wheel_link
             ├── caster_fork
             ├── pusher_link
             ├── lidar_link
             └── camera_link
                 └── camera_optical_frame
```

- Gazebo DiffDrive `odom → base_footprint` hareket dönüşümünü verir.
- `robot_state_publisher`, URDF joint tanımından `base_footprint → base_link → sensor/link` dönüşümlerini verir.
- Mapping sırasında SLAM Toolbox `map → odom` verir.
- Mission sırasında AMCL `map → odom` yayınlar. SLAM ve AMCL'yi aynı anda `map → odom` sahibi yapmamak gerekir.

REP-105 `map` ve `odom` frame'lerinin rolünü tanımlar: `odom` kesintisiz ama sürüklenen kısa vadeli odometri referansı; `map` uzun vadeli küresel referans fakat yeni localization güncellemesinde küçük sıçrama yapabilir. Bu yüzden kısa yerel hareket takibi `odom`'da, kalıcı hedef/harita konumlaması `map`'te anlamlıdır.

### Arena koordinatı ile map koordinatı

Ödev dünya koordinatında robot başlangıcını (-2.4, -1.4) olarak belirler. Harita robotun resmi başlangıç noktasında (0,0) başlatılır. Bu nedenle:

```text
map_x = arena_x + 2.4
map_y = arena_y + 1.4
arena_x = map_x - 2.4
arena_y = map_y - 1.4
```

Bu yalnızca öteleme; yön/yaw aynı kalır. Dolayısıyla resmi başlangıç map'te (0,0,0) olur. `cube_vision` gözlemi map koordinatında yayımlar; mission'daki `observe()` bu offset'i çıkararak arena koordinatına döner. `arena.py` hedef ve clearance hesabını resmi arena koordinatında tutar; hedefe Nav2 goal gönderirken offset'i tekrar ekler.

Harita dosyasındaki `origin: [-0.618, -0.620, 0]` ise PGM raster grid'inin map frame'indeki sol-alt köşe orijinidir; **arena-map dönüşümündeki [2.4,1.4] ofseti değildir**. İki farklı “origin” kavramını karıştırmayın:

1. Robot başlangıcını arena koordinatından map'e çeviren referans ötelemesi.
2. Occupancy grid resminin ilk hücresinin map koordinatı.

### Kamera optik çerçevesi ve dönüşüm

Robot çerçevesinde x ileri/y sol/z yukarı iken kamera optical frame'de z kamera önüne, x görüntü sağına, y görüntü aşağısına bakar. Bir pixel koordinatı doğrudan metre değildir. Kamera iç matrisi `K` ile pikselden yaklaşık ışın yönü çıkarılır; kamera dış pozu/rotation'ı TF'den alınır; ışın z=0 olan düzleme veya model geometrisine kesiştirilir. TF2 dönüşümü, `camera_optical_frame` koordinatını gözlem zamanındaki `map` frame'ine taşır.

---

## 9. SLAM ve harita oluşturma

### SLAM ne demektir?

**SLAM (Simultaneous Localization and Mapping)** robotun bir yandan nerede olduğunu kestirirken bir yandan çevre haritasını oluşturmasıdır. Bu projede SLAM Toolbox 2B LiDAR taraması, odometri ve TF kullanır. Sadece SLAM çalıştırmak yeterli değildir: robotun alanı gezmesi, taramaların örtüşmesi ve haritanın kaydedilmesi gerekir.

SLAM Toolbox taramaları odometri tahminiyle eşleştirir, scan-matching ile poz düzeltmesi yapar ve pose graph/loop closure üzerinden daha önce görülen yerlere dönüldüğünde birikmiş hata azaltabilir. `slam.yaml`'de online asynchronous mapping, 0.03 m harita çözünürlüğü, scan matching ve loop-closing ile Ceres solver ayarları bulunur. “Asynchronous” sensör verisinin gelişinden bağımsız işleme düzenidir; simülasyon saati veya harita doğruluğu garantisi değildir.

### Haritalama komutu ve survey

1. `scripts/project start mapping gui:=true rviz:=true` simülasyon, bridge, SLAM ve RViz'i açar.
2. `scripts/project explore --trajectory .runtime/demo/survey.csv` `explore_arena` düğümünü çalıştırır.
3. Explorer `map → base_footprint` TF'ini kullanır ve 18 belirlenmiş waypoint'i takip eder. İstenen waypoint koordinatları resmi arena koordinatıdır; node map koordinatındaki TF'den başlangıç ötelemesini çıkarır.
4. `scripts/project save-map .runtime/demo/arena` Nav2 Map Saver'a canlı `/map` grid'ini kaydettirir.
5. `tests/mapping_runtime.py` ve `tests/check_map.py` harita verisini ve geometri ölçütlerini kontrol eder.

Ödev öncesi mapping timed mission değildir. README'de belirtilen test ve komutlar haritayı kaydeder; görev/mission başlatma servisi ayrı aşamadır. Gerçek arena ölçümü ve tekrarlanabilirlik için [M03 kabul kriterlerine](ACCEPTANCE_CRITERIA.md) bakın.

### Occupancy grid ve PGM/YAML

`nav_msgs/msg/OccupancyGrid` bir hücre dizisi ve `MapMetaData` taşır: grid genişliği/yüksekliği, metre/hücre çözünürlüğü, origin. Her hücre serbest, dolu veya bilinmeyen olasılığı/etiketi içerir. Kaydedilmiş `competition.yaml`:

- `image: competition.pgm`: piksellerde sınıflandırılmış harita görüntüsü.
- `resolution: 0.030`: bir hücre 3 cm.
- `origin`: sol alt hücrenin map koordinatı ve yaw'ı.
- `mode: trinary`: üç sınıflı harita formatı.
- `occupied_thresh`, `free_thresh`, `negate`: pikselin dolu/serbest dönüşüm kuralları.

Harita değerini sadece görüntüden okumayın: PGM pixel yönü, grid satırlarının bellekteki yönü ve map koordinatı arasında dönüşüm vardır. Bu nedenle repo `check_map.py` ile map içeriğini geometrik olarak ölçer.

### SLAM'in çevre kaynaklı sınırı

Küp yüksekliği 0.18 m, LiDAR scan plane 0.25 m olduğu için küpler lidar düzlemine girmez. Harita duvarları ve arena yapısını temsil etmeli; küpleri “harita engeli” olarak kalıcı şekilde kaydetmemelidir. Küplerin düşük yüksekliği RGB kamerayla algılanması tasarım kararıdır.

Depoda ayrıca, doğrulanmış container içindeki SLAM Toolbox 2.8.5 sürümünde Karto raster sınır hatası bulunduğu ve `scripts/project setup` gerekirse Jazzy için sabitlenmiş upstream commit'i `.runtime/slam` overlay'inde derlediği belgelenmiştir. Bu teknik workaround bağımlılık çözümlemesinin değil, belirli sürüm hatasının proje izolasyonunda çözümüdür; temiz public base image build'i dokümanlarda UNVERIFIED olarak kalır.

---

## 10. Harita üzerinde konumlama: AMCL

**AMCL (Adaptive Monte Carlo Localization)**, bilinen harita ve LiDAR taramalarını kullanarak robot pozunu olasılıksal olarak kestirir. Particle filter adı verilen çok sayıda olası robot pozunu tutar; scan ile harita uyumuna göre olasılıkları günceller. Bu paket harita üretmez; mapping sırasında kaydedilmiş haritayı kullanır.

`nav2.yaml`'de:

- global frame `map`, odometry frame `odom`, robot frame `base_footprint`.
- `tf_broadcast: true`: AMCL `map → odom` dönüşümünün sahibidir.
- `set_initial_pose: true`, başlangıç pozu (0,0,0); resmi start ile uyumludur.
- sensör `scan_topic: /scan`, differential motion model.
- `min_particles=300`, `max_particles=1200`; ışın/laser modeli ve hareket gürültüsü parametreleri.

AMCL başlangıç pozu yanlışsa veya map ile gerçek sim world hizası tutmuyorsa Nav2 doğru plan yapamaz. Doğrulamada taze launch, resmi başlangıç, TF ve bağımsız Gazebo pozu karşılaştırılır. AMCL'nin `map → odom` dönüşümünü SLAM Toolbox'ın mapping oturumuyla aynı anda çalıştırmayın.

---

## 11. Nav2: planlama, kontrol ve davranış

**Nav2**, ROS 2 için mobil robot navigasyon framework'üdür. Bu proje Nav2'yi sıfırdan yazmıyor; Nav2 plugin'lerini YAML parametreleriyle yapılandırıp kendi görev node'undan `NavigateToPose` action'ı çağırıyor.

### Başlıca Nav2 bileşenleri

- **Map Server:** Kaydedilmiş PGM/YAML dosyasını `/map` olarak sunar.
- **AMCL:** Haritada robot konumunu kestirir ve `map→odom` TF üretir.
- **Planner Server / NavFn:** Global costmap üzerinde başlangıçtan hedefe hücre tabanlı rota arar. Bu projede A* seçeneği ve bilinmeyen alanı kullanmama ayarı bulunur.
- **Controller Server / Regulated Pure Pursuit (RPP):** Global rotanın yakın kısmını takip edecek hız komutlarını üretir. Eğrilik, maliyet ve çarpışma tahminiyle hızı regüle eder.
- **Costmap:** Robotun çevresindeki işgal/engel ve hareket alanı grid'i. Harita katmanı, LiDAR obstacle layer, inflation layer ve görev sırasında keepout filter gibi katmanlar birleştirilebilir.
- **Behavior Server:** Spin, backup ve wait gibi kurtarma/davranış eylemlerini sağlar.
- **BT Navigator:** Behavior Tree (BT) üzerinden action akışını ve navigasyon davranışını yürütür.
- **Lifecycle Manager:** Nav2 lifecycle node'larını doğru sırayla configure/activate eder.
- **Goal checker:** Robotun hedefe ulaştığını hangi pozisyon/yön toleransıyla kabul edeceğini belirler.

### Planner ile controller farkı

Planner “hangi hücrelerden geçeceğim?” sorusuna global bir yol verir. Controller “şu anda hangi doğrusal/açısal hızı üretmeliyim?” sorusunu yanıtlar. Planner'ın hücre yolu gerçek robot dinamiği değildir; controller sensör/costmap ile yola uyum sağlar. Her ikisi de tek başına görev stratejisi seçmez; küp sırası ve itme mantığı mission katmanındadır.

### Costmap, footprint ve inflation

Global costmap saved map üzerinde rota bulur. Local costmap `odom` çerçevesinde kayan 3×3 m pencere ve LiDAR obstacle marking/clearing kullanır. Engele yakın bölgeler inflation layer ile artan maliyet alır; robotu duvarı “fiziksel olarak büyütmeden” engelden uzak rota seçmeye teşvik eder.

Costmap robotu dairesel nokta değil **footprint** poligonu olarak ele alabilir. YAML'deki 6 köşeli footprint, pusher'ı da kapsar; 0.012 m padding model belirsizliği için ek pay; inflation radius 0.36 m'dir. Footprint ile inflation aynı şey değildir:

- footprint robot geometrisinin kapladığı alan ve çarpışma kontrolüdür.
- inflation engel çevresindeki maliyet gradyanıdır.

Misyon launch'ı global keepout radius 0.402 m ve local radius 0.132 m maskeleri üretir. Küp merkezleri kamera tarafından bulunur; global planner küpten uzak dolaşır, yerel controller'a ise robot footprint'i ve yakın temas yaklaşımına izin veren daha küçük tampon bırakılır. Yakın yaklaşımda bu filtreler, mission'ın doğrudan push moduna geçmesine kadar Nav2'nin robotu küpün içine sürmemesi için önemlidir.

### Action ve BT davranışları

`cube_mission.navigate()` `NavigateToPose.Goal` gönderir, goal kabulünü ve sonucu bekler. Action'ın iptal edilebilir olması, uzun hareketin durdurulması için önemlidir. Ancak “action iptal isteği gönderdim” demek Nav2'nin durduğunu doğrulamak değildir: kod cancel acknowledgement ve sonuç gelmezse `NavigationUncertain` oluşturur ve doğrudan sürüşe geçmek yerine güvenli durur.

Nav2'nin BT XML'leri [`push_approach.xml`](../ros2_ws/src/pushing_navigation/config/push_approach.xml) ve [`push_navigate.xml`](../ros2_ws/src/pushing_navigation/config/push_navigate.xml) gibi özel kontrol akışını tanımlar. Competition launch, sadece küpe yaklaşma goal'larında pozisyon-only goal checker kullanır. Son yön hizalamasını Nav2 progress checker'ının duvara yakın yerde başarısız olabileceği son dönüşten ayırır; robot durduktan sonra görev kontrolcüsü bunu geometry clearance kontrolleriyle yapar.

### Hız parametresi ve güvenlik guard'ı

RPP'nin `desired_linear_vel` değeri 0.42 m/s; resmi yarış tavanı olan 0.8 m/s'den düşüktür. `velocity_guard` son ROS çıkışında yine 0.8 m/s ve 1.5 rad/s sınırını uygular; controller'daki daha düşük nominal hız ile guard'daki yasal hard limit farklı amaçlara hizmet eder. Bir parametreyi değiştirirken sadece YAML'e değil, bu guard'a, Gazebo DiffDrive plugin sınırlarına, evaluator ölçümlerine ve acceptance testlerine de bakılmalıdır.

---

## 12. Kamera algısı: görüntü pikselinden map pozuna

`cube_vision` ROS node'u [`/camera/camera_info`](../ros2_ws/src/pushing_simulation/config/bridge.yaml) ve `/camera/image_raw` aboneliği alır; kamera Optical frame ve kalibrasyon tutarlılığını denetler. Her görüntü için:

1. Görüntü damgası artıyor mu ve görüntü yeterince taze mi kontrol eder.
2. O görüntünün damgasındaki `map → base_footprint` TF'ini alır; ilk seferde `base_footprint → camera_optical_frame` dış kalibrasyonunu alır.
3. Gerekirse `CameraInfo` distorsiyon katsayılarıyla görüntüyü düzeltir.
4. BGR görüntüyü HSV renk uzayına çevirip her renk için hue/saturation/value eşik maskesi oluşturur.
5. Morfolojik close/open ile küçük boşluk/noise azaltır, konturları çıkarır.
6. Alanı küçük, konveks gövde oranı düşük, boyut oranı uymayan veya görüntü kenarlarında kullanılamayacak kadar kesilen adayları eler.
7. Kamera matrisi ve kamera pozu ile 0.18 m dik küpün 3B köşelerini görüntüye projekte eder; ölçülen silhouette ile uyum sağlayacak küp pozu için least-squares optimizasyonu yürütür.
8. Farklı renklerden adaylar içinde en uygun ve yeterli güvenli gözlemleri üretir; 2 m çalışma menzilinin ötesini reddeder.
9. Aynı renk ölçümlerini yakın zaman/konum içindeyse yumuşatır; en az iki ardışık uyumlu örnek sonrası `/pushing/cube_observation` yayımlar.
10. Opsiyonel debug görüntüsü ve kısa ömürlü RViz cube marker'ları üretir.

### HSV neden?

RGB kanallarının ışık değişimiyle birlikte değişmesi, doğrudan “R en büyükse kırmızı” gibi bir eşiği hassas kılar. HSV'de Hue renk tipine, Saturation rengin ne kadar doygun olduğuna, Value parlaklığa daha doğrudan karşılık gelir. OpenCV `inRange` aralığıyla bu kanallar için maske üretir. Kırmızı hue ekseninde 0 ve 179 uçları civarında sarıldığı için kod iki red bandı kullanır. Eşikler bu Gazebo ışığı/materiali ve simüle kamera için ayarlanmıştır; gerçek kamerada beyaz dengesi, gölge ve ışık değişiminde tekrar kalibrasyon gerekir.

### Geometrik tahmin ve belirsizlik

Pin-hole kamera modeli yaklaşık olarak:

```text
u = fx * X/Z + cx
v = fy * Y/Z + cy
```

`(u,v)` piksel konumu, `(X,Y,Z)` kamera optical frame nokta koordinatı, `fx,fy,cx,cy` iç kamera matrisi terimleridir. Bu ilişki pikseli 3B noktaya çevirmek için tek başına yeterli değildir; derinlik `Z` bilinmelidir. Proje küpün bilinen boyutunu (0.18 m) ve görünen yüzey/köşeleri kullanarak olası pozları uydurur; yalnızca bbox genişliğinden tek formülle derinlik çıkarmaya çalışmaz.

Algılayıcıdaki hata kaynakları: kısmi occlusion, küpün kadrajdan taşması, yanlış renk maskesi, eğik görüş, kamera kalibrasyonu, yanlış görüntü damgasıyla TF, çözünürlük uyumsuzluğu ve küpün döndürülmüş olması. Kod confidence ve residual/overlap kontrolleriyle bazılarını reddeder. Güven skoru bir olasılık garantisi değildir; kabul doğruluğu testte gerçek Gazebo pozuyla bağımsız karşılaştırılır.

`cube_mission.observe()` güveni 0.55'ten küçük, yanlış frame, NaN/Inf, makul arena dışı veya eski observation'ı atar. Keepout haritasını başlatmak için daha da sıkı şartlar ister: merkezlenmiş görüş, uygun mesafe ve güven. İlk survey sırasında edinilen ölçü, Nav2 maskesi için küp konumunu başlatır; görevde küp hareket ettikçe taze gözlemle güncellenir.

---

## 13. Arena geometri hesabı ve güvenli yaklaşım

[`arena.py`](../ros2_ws/src/pushing_mission/pushing_mission_core/arena.py) görev stratejisini tümüyle öğrenilmiş planner'a bırakmaz. Arena sabit olduğundan hedefler, duvarlar, robot footprint'i ve bazı genel rota/mesafe geometrileri açıkça tanımlıdır.

- `TARGETS`: her rengin resmi hedef merkezi.
- `WALLS`: dört iç duvar segmentinin poligonları.
- `FOOTPRINT`: pusher dahil robotun düzlemsel çarpışma poligonu.
- `robot_clear(position, yaw, cubes)`: footprint'i yaw ile döndürür; arena sınırından, duvar poligonlarından ve diğer küplerden açıklığı kontrol eder.
- `line_clear(start, end, yaw, obstacles)`: yaklaşık her 4 cm'de bir robot footprint'ini örnekleyerek hareket doğrultusunun açık olup olmadığını denetler.
- `cube_line_clear(start, end, obstacles)`: küpün itme doğrultusunun duvar ve diğer küplerle çakışmasını kontrol eder.
- `can_turn(position, cubes)`: farklı yönlerde footprint'in dönme süpürme alanının açık olup olmadığını inceler.
- `pre_push(cube, target, obstacles, current)`: küp-target doğrultusunda bir başlangıç/approach pozu arar.
- `approach_staging(...)`: dar duvara yakın konumda Nav2 goal öncesi hizalı staging noktası seçmeye çalışır.

Bu hesaplar tam sürekli zamanlı fizik çarpışma ispatı değildir. Örnek aralığı, geometri marjı ve localization hatası önemlidir. Bağımsız evaluator ayrıca gerçek Gazebo trajectory'sini her 0.1 sim saniye civarında örnekleyip wall clearance ölçer. Statik plan testi ile fiziksel runtime clearance farklı kanıtlardır.

---

## 14. Mission: görev denetleyicisi

Mission node, “hangi küp sırada, önce nereye git, ne zaman doğrudan it, ne zaman dur ve yeniden ölç?” sorularını yönetir. Nav2 tek başına bunu bilmez.

### Durum makinesi fikri

Gerçek loglarda karşılaşacağınız durum/olay isimleri şunlara benzer:

`WAITING → READY → START → SEARCH → DETECT → PLAN → NAVIGATE_TO_PRE_PUSH → ALIGN → PUSH → RETREAT → REACQUIRE → VERIFY → NEXT_CUBE → COMPLETE`

Her maneuver hatası, sınırlı retry varsa `RECOVER`'a; süre aşımı `TIMEOUT`'a; güvenli devam edilemeyen hata `SAFE_STOP`'a gider. Bunlar ROS lifecycle state'leri değildir; mission'ın kendi event/status alanındaki uygulama durumlarıdır.

- **WAITING/READY:** Nav2 lifecycle, action server, TF, map, sensör ve ilk mavi taze observation gibi readiness koşulları beklenir. Start service yalnız READY iken başarılı olur.
- **START:** sim ve wall monotonic başlangıç zamanı kaydedilir. 480 s görev sınırı başlar.
- **SEARCH/DETECT:** survey görüş noktalarından küp merkezleri kamera üzerinden bulunur; başlangıç keepout maskeleri yayımlanır.
- **PLAN:** hedefe giden küp hattı, diğer küpler, duvarlar ve robot açıklığına göre segment belirlenir.
- **NAVIGATE_TO_PRE_PUSH:** Nav2 action ile robot, küpe itme yönünün arkasındaki poza gelir.
- **ALIGN:** robotun yönü ve görüntüdeki küp bearing'i itme yönüyle eşleştirilir.
- **PUSH:** küçük hızla, kısa odometri artımları ve görüntüden ölçülen ilerleme sınırlarıyla küp itilir.
- **RETREAT/REACQUIRE:** robot geriye çıkar; küp yeniden görünür olunca güncel merkezi ölçülür.
- **VERIFY:** önceki/yeni küp merkezi arasındaki izdüşümsel ilerleme kontrol edilir. Yetersiz ilerleme güvenli retry veya SAFE_STOP'a neden olur.
- **NEXT_CUBE/COMPLETE:** küp mission toleransında hedefe ulaştıysa sonraki renge geçilir; tamamlanınca duruş korunur.

Mission'ın başlangıç sırası `green,red,blue`. Green batı koridorunu açar; kırmızı ve mavi, green tesliminden sonraki rota seçimini kullanabilir. Bu sıra arena geometrisine özel stratejidir; genel Nav2 davranışı değildir.

### Kontrollü itme nasıl işler?

Mission küp-target yön vektörünü hesaplar, yaklaşma noktasını küpün arkasında seçer ve doğrudan harekete geçmeden önce Nav2'yi durdurup mux sahibini değiştirir. İtme 0.185 m/s gibi düşük hızla çalışır; komut heading hatası ve kamera bearing'i ile düzeltilebilir. Görüntü kaybolduğunda sınırlı mesafe kadar hareket edilebilir; bu “körken süresiz ilerle” anlamına gelmez. İtme mesafesi/odometri ilerlemesi sonrası robot durur, geri çekilir ve taze küp merkeziyle doğrulama yapar.

Mission hedef merkezine gitmeyi değil, hedefe yaklaşan küpü **doğru renkli alanın içine** taşımayı amaçlar. Son hedeften önce route segmentleri, duvar açıklıkları ve diğer küpler göz önüne alınır. Küpün sınırdan geçişi ve tam alan içine girişi test evaluator tarafından bağımsız doğrulanır.

### Süre ve hata sınıfları

- `ManeuverFailure`: bir hareket/algı/nav aşaması beklenen sonucu vermedi.
- `MissionTimeout`: görev süresi doldu; terminal olay `TIMEOUT`.
- `DirectMotionUnavailable`: doğrudan hareket için sensör/TF tazeliği bir wall-time penceresinde geri gelmedi; mission Nav2'ye atlamadan durur.
- `NavigationUncertain`: Nav2 goal iptal/sonuç durumu doğrulanamadı; doğrudan hız kontrolü sahipliği devralmaz.

Bu hata sınıflandırması neden önemlidir? Bütün hataları tek genel `except` ile retry etmek, aslında hâlâ Nav2 kontrolündeki robot üzerine doğrudan komut bindirebilir. Burada belirsiz Nav2 kontrolü veya bayat algı güvenli duruş nedenidir.

---

## 15. Sürüş komutu sahipliği ve güvenlik

İki bağımsız hareket kaynağı vardır:

1. Nav2 controller/behavior server: `/pushing/nav_cmd`.
2. Mission'ın hizalama/itme/geri çekilmesi: `/pushing/push_cmd`.

`command_mux` yalnız mission'ın heartbeat ile belirttiği mevcut sahibi (`nav` veya `push`) tarafından gelen komutu kabul eder. Sahiplik değişince önceki komut zaman damgasını temizler ve kısa geçiş sessizliği uygular. Sahiplik heartbeat'i kaybolursa veya aktif kaynak yeni komut üretmezse çıkış sıfır `Twist` olur.

Ardından `velocity_guard`:

- doğrusal x hızını ±0.8 m/s, yaw hızını ±1.5 rad/s aralığına kırpar;
- NaN/sonsuz hız alanlarını sıfıra çevirir;
- son `/cmd_vel` girişinden 0.35 s fazla geçtiyse sıfır komut üretir.

Özet:

```text
Nav2 ── /pushing/nav_cmd ──┐
                           ├─ command_mux ─ /cmd_vel ─ velocity_guard ─ bridge ─ Gazebo
Mission ─ /pushing/push_cmd┘
                ↑
      /pushing/drive_owner heartbeat
```

İki node'un ikisi de “safety guard” değildir: mux **kaynak sahipliği**ni, velocity guard **sayısal hız/tazelik sınırlarını** uygular. Mission ise sensör/TF tazeliği, duvar/footprint açıklığı ve küp ilerlemesini kontrol eden daha üst düzey policy uygular. Üç ayrı kontrol seviyesi birbirinin yerine geçmez.

Kural: güvenilir olmayan sensör veya belirsiz hareket sahipliği halinde “best effort devam et” yerine dur. Bu repo testlerinde mux sahipliği, eşzamanlı Nav2/push komutları, aşırı hız, NaN/Inf, stale input ve heartbeat kaybı izole ROS graph'ında denenmiştir.

---

## 16. Bağımsız evaluator ve “ground truth”

**Ground truth**, simülatörün bildiği gerçek model pozudur. Gerçek robotta bu bilgi kontrolcüye hazır sunulmaz; yalnızca sim testinde hakem/evaluator için kullanılabilir.

`tests/competition_runtime.py`:

- görev başlamadan önce Gazebo world'den robot ve üç küp pozunu kontrol eder;
- mission event/status akışını, odometriyi ve guard çıkış hızlarını dinler;
- Gazebo pose probe ile robot/küp gerçek pozlarını örnekler;
- robot wall clearance, tilt, küp hareketi ve arena açıklık geçişlerini hesaplar;
- her küpün dönük 8 köşesini hedef çerçevesine dönüştürür ve hepsinin 0.60×0.60 alan içinde olup olmadığını kontrol eder;
- küp robot merkezinden en az 0.445 m uzakta olmalı ve tam containment dwell süresi boyunca bozulmamalıdır;
- hız, süre, terminal mission durumu, istenmeyen başka küp hareketi ve son duruş koşullarını birleştirerek `summary.json` üretir.

Yönelim neden dikkate alınır? Kare küpün merkezi hedef içinde olsa bile 45° döndürülmüş küpün köşeleri hedef dışına taşabilir. Bu nedenle evaluator sadece merkez koordinatına bakmaz. Gerçek competition pass ölçütü de “merkez hedefe yakın” değil, tüm küpün doğru hedef alanında olmasıdır.

Evaluator hedef alanının görsel rengine bakıp kamera koduna teslim sonucu söylemez. Test kodu Gazebo truth'u okur; mission `GazeboProbe` import etmez ve `/model/.../pose` truth topic'ine kontrol feedback'i bağlamaz. Bu ayırım, algılayıcının kendi başarısını haksız ground-truth desteğiyle ölçmesini önler.

`unintentional_displacement` testindeki eşik, diğer küpte beklenmeyen 0.016 m üzeri harekete duyarlıdır. Bu bir fizik contact sensor değildir; çok hafif temasın algılanmasına dair sınırlaması `TEST_PLAN.md`'de açıklanmıştır.

---

## 17. Projeyi çalıştırmak ve günlük geliştirme

CLI Bash ile çalışır. Referans iş akışı Ubuntu 24.04 + Docker + proje imajıdır; Windows host üzerinde Bash/WSL ve Docker Linux engine erişimi gerekir. CLI, `PUSHING_BACKEND` ile `docker` veya uyumlu `native` ortam seçebilir. Bir yerde kendi kafanıza göre `ros2 launch` çalıştırmak izolasyon/ortam değişkenlerini atlayabilir; temel kullanım `scripts/project` üzerinden olmalıdır.

### Ortam hazırlama ve ilk derleme

```bash
export PUSHING_BACKEND=docker
scripts/project setup
scripts/project doctor
scripts/project build
```

- `setup`: Docker imajını kurar/rosdep bağımlılıklarını kontrol eder ve gerekiyorsa SLAM düzeltme overlay'ini hazırlar.
- `doctor`: host/backend ve ROS/Gazebo sürümlerini kontrol eder.
- `build`: Jazzy underlay üstüne bu workspace'i colcon ile derler.
- `PUSHING_BASE_IMAGE`: varsayılan kabul edilmiş imaj dışında özel image kullanmak için; public clean-base tarifi ayrıca test edilmelidir.

### Dünya, robot, mapping, navigation, competition

```bash
# Yalnız arena
scripts/project start arena gui:=true
scripts/project exec python3 tests/arena_runtime.py
scripts/project stop

# Robot ve sensör entegrasyonu
scripts/project start simulation gui:=true
scripts/project exec python3 tests/robot_runtime.py --initial-only
scripts/project stop

# Harita oluşturma
scripts/project start mapping gui:=true rviz:=true
scripts/project explore --trajectory .runtime/demo/survey.csv
scripts/project save-map .runtime/demo/arena
scripts/project exec python3 tests/mapping_runtime.py --map .runtime/demo/arena.yaml
scripts/project exec python3 tests/check_map.py .runtime/demo/arena.yaml --result .runtime/demo/map-check.json
scripts/project stop

# Harita üzerinde AMCL/Nav2
scripts/project start navigation gui:=true rviz:=true
scripts/project validate m04 --prefix "navigation-$(date +%Y%m%d-%H%M%S)"
scripts/project stop

# Resmi otonom yarış
scripts/project start competition gui:=true rviz:=true
scripts/project trial "official-demo-$(date +%Y%m%d-%H%M%S)"
scripts/project stop
```

Headless çalışmada `gui:=true rviz:=true` argümanları çıkarılır. Run adı yeni olmalı; `trial` sonuçları `artifacts/results/<run>/` altına yazılır. Mission start ve evaluator hazır olma akışını `scripts/run-trial.sh` koordine eder. Yarışta evaluator başlamadan önce resmi başlangıç/scene doğrulaması yapar, sonra `/pushing/start` çağrısı zamanlayıcıyı başlatır.

### Çalışan sistemi incelemek

```bash
# ROS graph'i incele
scripts/project exec ros2 node list
scripts/project exec ros2 topic list -t
scripts/project exec ros2 action list -t
scripts/project exec ros2 service list -t

# Mesaj sıklığını ve son örnekleri gör
scripts/project exec ros2 topic hz /scan
scripts/project exec ros2 topic echo --once /pushing/cube_observation

# Frame zinciri / iki frame arasındaki dönüşüm
scripts/project exec ros2 run tf2_ros tf2_echo map base_footprint
scripts/project exec ros2 run tf2_tools view_frames

# Sim saatinin gerçekten aktığını kontrol et
scripts/project exec ros2 topic echo --once /clock

# Gazebo Transport topic ve world bilgisi (container içi)
scripts/project exec gz topic -l
scripts/project exec gz service -l
```

CLI `exec` proje environment'ını yeni bir komut için kurar. Hali hazırda çalışan container/oturuma yalnız bağlanmak için `exec-running` modu kullanılabilir. Proje durdurulurken `scripts/project stop` kullanın: proje dokümantasyonundaki invariant, yalnız bu çalışma alanına ait container/launch process group'unu durdurmaktır. Genel `docker stop`/isimle süreç öldürme gibi sistem çapında işlem yapmayın.

### Temiz kaynak rebuild ile kurulu kodu ayırma

ROS paketleri derleme sonrası `install/` altından çalışabilir. Kaynak değişti ama eski install kopyası kullanılıyorsa davranış beklenmedik olur; `--symlink-install` bu riski azaltır, yine de build sonucu/log'u doğrulayın. Launch dosyaları ROS package share alanından bulunur. Yarış öncesi hash/provenance kaydı, hangi dosyanın çalıştığını ayırmaya yardımcı olur.

---

## 18. Test ve kabul kapıları

Bu projede PASS statik kod incelemesi demek değildir; acceptance dokümanının istediği runtime ve ölçüm kanıtı gerekir.

| Milestone | Öğrettiği/kanıtladığı şey |
|---|---|
| M00 | Jazzy/Harmonic sürümlerini ve paket bağımlılıklarını sabitlemek; izole underlay/overlay ve clean build. |
| M01 | SDF arena ölçülerini, renk/malzeme, fizik saati ve Gazebo world'ünü gerçek çalışmada doğrulamak. |
| M02 | Robot link/TF, sensor topic, hız sınırı, dönüş/ileri hareket ve fiziksel pusher temasını ölçmek. |
| M03 | Gerçek LiDAR'dan SLAM haritası kaydetmek; PGM/YAML grid'ini duvar, koridor ve boş alanla karşılaştırmak. |
| M04 | Fresh map + AMCL ile Nav2 action'larını iki açıklıktan geçirip dönüş rotasında fiziksel clearance doğrulamak. |
| M05 | Üç renk, boş hedef false-positive kontrolü ve map/base poz hatasını bağımsız Gazebo truth ile ölçmek. |
| M06 | Her renk için ayrı resmi layout itme senaryosu ve öteki küplerin sabit kalmasını test etmek. |
| M07 | Tam sırada 3/3 otonom teslimin 480 s içinde olması. |
| M08 | GUI/headless, fault injection, regression ve tekrarlı resmi koşu kanıtı. |
| M09–M12 | Rapor/sunum, video, paket ve akademik/source teslimi. |

`BLOCKED` çalışmayı dış koşul engellemiş demektir; `UNVERIFIED` test henüz yapılmamış demektir. İkisi de “muhtemelen geçti” anlamına gelmez. Eski başarısız koşuların saklanması, test tarihçesinin sadece başarı seçkisinden ibaret olmamasını sağlar.

Repo `docs/STATUS.md`'deki son tarihli kanıtlara göre:

- M00–M08 PASS durumları kaydedilmiş.
- M08 final acceptance cohort: 5/5 tarihsel koşu 3/3; ortalama 441.7988 sim saniyesi ve 442.78998 wall saniyesi. Bu rapor eski kabul revizyonuna aittir.
- M12.1'de stale input sonrası doğrudan harekete/Nav2'ye kontrol bırakma hatası için düzeltme ve regresyon vardır. Kaydedilmiş confirmation GUI sonucu 3/3, 417.914 sim / 419.042 wall saniyesi ve sıfır recovery'dir.
- Fresh public-base temiz image build'i, native ROS host execution ve son öğrenci videosunun Unlisted URL/playback doğrulaması belgelerde UNVERIFIED/PENDING kalmıştır.
- Rapor/sunum teknik dosyaları PASS olsa da bireysel geliştirme katkılarının takımca doğrulanması beklemektedir.

Bunlar belgelenmiş repo sonuçlarıdır; bu döküman eklenirken simülasyon yeniden başlatılmadı.

---

## 19. Sorun giderme mantığı: katmandan başlayın

Sistemi debug ederken üst düzeyde “robot hareket etmiyor” demek yerine aşağıdan yukarıya ilerleyin:

### A. Ortam ve süreç

1. `scripts/project doctor` stack/ROS paketlerinin ve Docker imajının seçildiğini doğruluyor mu?
2. Yanlış ROS graph'ında mısınız? `ROS_DOMAIN_ID=74` ve proje `scripts/project exec` shell'ini kullanın.
3. Gazebo partition doğru mu? `GZ_PARTITION=istun_object_pushing_412`.
4. Proje container'ı ve launch prosesini yalnız proje CLI ile yönetiyor musunuz?

### B. Saat ve topic

1. `/clock` publish ediliyor ve artıyor mu?
2. `/scan`, `/odom`, image ve CameraInfo frekansları var mı? `ros2 topic hz` ile bakın.
3. `ros2 topic list -t` beklenen ROS adlarını ve message tipini gösteriyor mu?
4. ROS topic var ama mesaj yoksa bridge YAML topic adı/tipi/direction'ı ile Gazebo `gz topic -l` çıktısını karşılaştırın.
5. Node'ların `use_sim_time` ayarı ile sensor header stamp aynı zaman alanında mı?

### C. TF

1. `tf2_echo map base_footprint`, `odom base_footprint`, `base_link camera_optical_frame` çalışıyor mu?
2. Aynı `map→odom` edge'ini SLAM ve AMCL aynı anda mı yayınlıyor?
3. `CubeObservation.header.frame_id` ne? Gözlem koordinatı ile sayıyı yorumladığınız frame aynı mı?
4. `lookup_transform(..., stamp)` timestamp için geçmiş transform var mı? TF beklenmedik gelecekte/eskideyse sensor-queue latency veya sim saati kontrolü gerekir.

### D. Navigation

1. `/map` gerçekten dolu mu, saved YAML doğru image/origin/resolution gösteriyor mu?
2. AMCL lifecycle `active` mi? başlangıç pozu doğru mu?
3. `ros2 action list -t` `/navigate_to_pose` action server'ını gösteriyor mu?
4. Goal map frame'inde mi ve arena-map offset'i bir kez mi uygulandı?
5. Global plan iç duvar/keepout filtresinden geçiyor mu? Global ve local costmap farklı layer içerir.
6. Nav2 controller komutu `/pushing/nav_cmd` remap'ine gidiyor mu? Doğrudan `/cmd_vel` publisher ownership testini bypass edebilir.

### E. Görüntü/perception

1. CameraInfo ve Image frame_id `camera_optical_frame` mı; genişlik/yükseklik kalibrasyonla eşleşiyor mu?
2. Debug image'da renk maskesi/kontur görülüyor mu?
3. Görüntü damgası `last_stamp`'ten ileri mi, yaşı `<0.40 s` mi?
4. Görüş mesafesi 2 m çalışma aralığında mı, küp tüm siluetiyle ölçülebiliyor mu?
5. Tek kare observation üretilmemesi beklenen davranış olabilir; track en az iki uyumlu örnek bekler.
6. Map error şüpheliyse kameranın kalibrasyonu, TF zamanı, map/arena offset'i ve independent pose karşılaştırmasını ayrı ayrı kontrol edin.

### F. Görev ve hareket

1. Mission `/pushing/mission_status` üzerinde READY mi? READY yoksa start trigger henüz çağrılmamalıdır.
2. `mission_events` son olayı hangi fazda? PLAN, ALIGN, PUSH, RETREAT, VERIFY ayrımı olay günlüğünde tutulur.
3. Mux owner `nav`, `push` veya `stop` beklenen değer mi?
4. `/cmd_vel` komutuyla `/pushing/drive/cmd_vel` guard çıkışını karşılaştırın.
5. Stale input uyarısında hangi input yaşı yükselmiş? Kamera, LiDAR ve odometri ayrı akışlardır.
6. Robot duruyorsa safety guard/mux sıfır yayınlıyor olabilir; bunu arıza diye kapatmayın. Güvenlik katmanının neden durduğunu bulun.

---

## 20. Öğrenme sırası ve ilerleme egzersizleri

Bir kavramı değiştirmeden önce sonuç ölçütünü seçin. Aşağıdaki sıra her aşamada bir alt sistemi tanımayı kolaylaştırır:

1. **SDF'yi oku:** duvar, iç bariyer, hedef ve küplerin gerçek model/pose/collision geometri eşleşmesini çiz. `test_arena.py` hangi varsayımları doğruluyor?
2. **Xacro'yu oku:** `base_footprint`'ten sensör/pusher'a dönüşüm zincirini çıkar. LiDAR yüksekliğini toplama ile hesapla. `visual`, `collision`, `inertial` farkını kendi sözlerinle açıklayabilir misin?
3. **ROS graph'i aç:** yalnız simulation launch. Her topic üreticisi Gazebo mu, bridge mi, robot_state_publisher mı? `ros2 topic info -v` ile QoS bilgisi incele.
4. **TF ağacını çiz:** mapping sırasında `map→odom` sahibi kim, navigation sırasında kim? İki yayıncı olursa neden sorun çıkar?
5. **Map'i üret ve kaydet:** resolution, origin ve PGM pixel'i arena koordinatına bağla. Küp footprint'inin boş grid hücresinde kalmasını test et.
6. **Nav2 goal gönder:** başlangıç/goal frame'ini, action status'u, planı ve odometry TF'ini birlikte izle. “goal kabul edildi” ile “goal başarıyla tamamlandı” ayrımını gör.
7. **Perception'ı izole et:** CameraInfo ve image kaydet/incele; HSV maskesi, kontur ve geometric fit'i sırayla değerlendir. Gerçek pose'u yalnız test oracle'ı olarak kullan.
8. **Mission log'u takip et:** bir küp görevinde her phase'i ve command owner'ı eşleştir. Nav2 ile itme kaynağının aynı anda komut vermediğini doğrula.
9. **Fault testini izole çalıştır:** yalnız test için stale vision veya controller failure enjeksiyonu. Güvenli stop ve log kanıtını doğrula; resmi benchmark klasörlerinin üzerine yazma.
10. **Bir parametre değiştir:** değişmezleri yaz, sadece bir değişkeni değiştir, aynı kabul senaryosunu koştur, önce/sonra log/hata ölçüsünü karşılaştır. Başarısız sonucu da sakla.

Bu yaklaşım robotik debug için genel kuralı öğretir: **önce saat → transport → frame → state estimate → plan → controller → physics**. Üst katmanın yanlış görünen çıktısı çoğu kez alt katmandaki zamana, çerçeveye ya da veri tazeliğine dayanır.

---

## 21. Terimler sözlüğü

| Terim | Açıklama |
|---|---|
| **Actuation / actuator** | Robotu fiziksel olarak hareket ettiren motor veya aktüatör. Burada Gazebo DiffDrive iki tekerleği sürer. |
| **Action** | Geri bildirim/iptal destekli uzun ROS işlemi; Nav2 navigasyon goal'i. |
| **AMCL** | Bilinen occupancy-grid haritasında LiDAR ve hareket modeliyle olasılıksal robot localization'ı. |
| **Ament** | ROS 2 paket build/install araçları ve CMake/Python entegrasyon katmanı. |
| **Arena/world frame** | Ödevde robot ve hedeflerin tanımlandığı dünya koordinatları. |
| **BGR / RGB** | Görüntü kanal sırası; OpenCV `bgr8` isteyebilir, kamera sensörü RGB üretir. Kanal sırasını bilmeden threshold uygulamak renkleri bozabilir. |
| **Behavior Tree (BT)** | Bir eylem ağacında koşul, tekrar, fallback ve görev node'larını düzenleme yöntemi; Nav2 navigator kullanır. |
| **Bridge** | Gazebo Transport mesajını ROS 2 tipi/topic'ine, veya tersine çeviren `ros_gz_bridge`. |
| **Callback** | ROS mesajı, timer ya da service olayı geldiğinde executor tarafından çağrılan fonksiyon. |
| **CameraInfo** | Kamera iç parametre ve distortion metaverisi; piksel ışınlarını geometriye bağlar. |
| **Collision geometry** | Fizik motorunun temas hesabında kullandığı hacim; visual mesh'ten farklı olabilir. |
| **Colcon** | Bir ROS workspace'inde birden fazla paketi bağımlılık sırasıyla derleyen CLI. |
| **Command mux** | Birden çok hız kaynağı arasından yalnız aktif sahibin komutunu ileten node. |
| **Confidence** | Bir algı tahmininin dahili kalite puanı; olasılık garantisi değildir. |
| **Costmap** | Navigasyonun engelleri ve geçilebilirlik maliyetlerini temsil eden hücre haritası. |
| **DDS** | Dağıtık publish/subscribe taşıma katmanı; ROS 2 RMW uygulamalarının çoğunun altında çalışır. |
| **DiffDrive** | Sol/sağ teker hız farkıyla doğrusal ve açısal gövde hareketi üreten diferansiyel sürüş modeli/plugin'i. |
| **Domain ID** | ROS 2 discovery alanı numarası; farklı ROS uygulama graph'larını ayırmaya yarar. |
| **Dwell time** | Bir koşulun kesintisiz sağlanması gereken bekleme süresi; evaluator containment teyidinde kullanır. |
| **Evaluator** | Testte gerçek sim pozlarını bağımsız ölçen ve sonucu dosyaya yazan bileşen; mission kontrolcüsü değildir. |
| **Footprint** | Robotun yatay düzlemdeki kapalı geometrik izdüşümü; çarpışma ve clearance kontrolünde kullanılır. |
| **Frame** | Koordinat ekseni ve orijin tanımı; aynı point farklı frame'lerde farklı anlam taşır. |
| **Gazebo Transport** | Gazebo'nun kendi topic/service haberleşme sistemi. |
| **Ground truth** | Simülatörün sakladığı gerçek dünya/model state'i; bu projede yalnız evaluator/testte kullanılır. |
| **HSV** | Hue, Saturation, Value renk uzayı; renk sınıflandırma maskesi üretmeye yarar. |
| **Inflation** | Engel çevresinde costmap maliyet alanını genişletme/oluşturma yöntemi. Robot footprint'i değildir. |
| **Inertial / inertia** | Kütle ve dönmeye karşı atalet bilgisi; fizik simülasyonu için gereklidir. |
| **Joint** | Robot link'lerini bağlayan sabit/hareketli eklem. |
| **Keepout filter** | Belirli grid alanını planner/controller için geçilemez veya maliyetli yapan costmap filtresi. |
| **LaserScan** | Açısal indeksli mesafe örnekleri içeren 2B LiDAR ROS mesajı. |
| **Lifecycle** | Bir ROS node'un configure/activate/deactivate gibi kontrollü çalışma durumları. |
| **LiDAR** | Lazer ışığının dönüş zamanından uzaklık ölçen sensör. Bu projede tek yatay düzlemde mesafe tarar. |
| **Localization** | Robotun bilinen bir haritaya göre mevcut pozu/yönünü kestirmesi. |
| **Map frame** | Uzun vadeli dünya referansı; bu projede resmi robot başlangıcında başlar. |
| **Message timestamp** | Sensor/algı örneğinin üretim anı. Gözlem ile TF'i doğru zamanda eşlemek için kullanılır. |
| **Middleware** | ROS node'ları arasında mesaj taşıyan katman; ROS 2'de RMW aracılığıyla DDS uygulanabilir. |
| **Node** | ROS graph'e topic/service/action/parameter uçlarıyla katılan çalışan bileşen. |
| **Odometry (`odom`)** | Kısa vadeli gövde hareket kestirimi; sürekli ama drift edebilir. |
| **Occupancy grid** | Alanı serbest/dolu/bilinmeyen hücrelere ayıran harita. |
| **Optical frame** | Kamerada z ileri, x sağ, y aşağı koordinat çerçevesi. |
| **Overlay workspace** | Jazzy underlay paketlerinin üstüne proje/özel derleme paketlerini ekleyen ROS environment katmanı. |
| **PGM/YAML** | Haritanın raster görseli ve çözünürlük/origin/threshold metaverisi. |
| **Pose** | Konum ve yönelim birleşimi. 2B için x/y/yaw; 3B ROS mesajında position + quaternion. |
| **Publisher/subscriber** | Topic üreten/alan uçlar. |
| **QoS** | Reliability, history, durability gibi mesaj aktarım sözleşmesi. |
| **RMW** | ROS Middleware interface; ROS istemci kütüphanesi ile DDS backend arasındaki soyutlama. |
| **ROS graph** | Birbirini keşfeden ROS node ve topic/service/action uçlarının ağı. |
| **RPP** | Regulated Pure Pursuit; rota takip ederken eğrilik/maliyet/çarpışma riskine göre hızı ayarlayan Nav2 controller plugin'i. |
| **SDF** | Gazebo world, model, link, collision, visual, physics ve plugin tarif formatı. |
| **SLAM** | Robotun eşzamanlı olarak pozunu ve haritayı kestirmesi. |
| **TF2** | Frame dönüşümlerini zaman bilgisiyle yayınlama, tamponlama ve sorgulama kütüphanesi. |
| **Topic** | Tipli mesaj akışı; birden fazla publisher/subscriber olabilir. |
| **URDF** | Robot kinematik/kinetik yapı, link ve joint açıklama formatı. |
| **Velocity guard** | Hız değerini üst sınırla kısıtlayıp eski komutta sıfıra düşüren safety node. |
| **Xacro** | Parametreli/makrolu XML ile URDF üretme aracı. |

---

## 22. Resmi ve birincil kaynaklar

Aşağıdaki bağlantılar genel kavram/uygulama için birincil kaynaktır. Kod davranışı için depo içi dosya linkleri yukarıda verilmiştir. Nav2 web dokümanı sürekli güncellendiğinden kurulu Jazzy sürümünün kesin parametre davranışı için repo'nun `nav2.yaml`, Jazzy paketleri ve Jazzy upstream kaynağı birlikte incelenmelidir.

### ROS 2 Jazzy

1. [ROS 2 Jazzy — Topics](https://docs.ros.org/en/jazzy/Concepts/Basic/About-Topics.html): publish/subscribe ve tipli mesaj akışı.
2. [ROS 2 Jazzy — Services](https://docs.ros.org/en/jazzy/Concepts/Basic/About-Services.html): kısa request/response çağrısı.
3. [ROS 2 Jazzy — Actions](https://docs.ros.org/en/jazzy/Concepts/Basic/About-Actions.html): uzun işlem, feedback ve cancel.
4. [ROS 2 Jazzy — TF2](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Tf2.html): zamana bağlı frame transformları.
5. [ROS 2 Jazzy — QoS](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Quality-of-Service-Settings.html): reliability, history, durability ve sensor-data QoS.
6. [ROS 2 Jazzy — Executors](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Executors.html): callback'lerin çalıştırılması.
7. [ROS 2 Jazzy — Parameters](https://docs.ros.org/en/jazzy/Concepts/Basic/About-Parameters.html): node parametre modeli.
8. [ROS 2 Jazzy — URDF tutorials](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/URDF/URDF-Main.html): URDF, Xacro, link ve joint.
9. [ROS 2 Jazzy — colcon tutorial](https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Colcon-Tutorial.html): workspace build akışı.
10. [REP-103 — Units and coordinate conventions](https://www.ros.org/reps/rep-0103.html): SI birimleri, x-forward/y-left/z-up ve optical frame eksenleri.
11. [REP-105 — Mobile platform frames](https://www.ros.org/reps/rep-0105.html): `map`, `odom`, `base_link` semantiği.
12. [ROS 2 Jazzy message definitions](https://docs.ros.org/en/jazzy/p/sensor_msgs/msg/LaserScan.html): `LaserScan` mesaj alanları. Diğer temel tipler: [`Image`](https://docs.ros.org/en/jazzy/p/sensor_msgs/msg/Image.html), [`CameraInfo`](https://docs.ros.org/en/jazzy/p/sensor_msgs/msg/CameraInfo.html), [`Odometry`](https://docs.ros.org/en/jazzy/p/nav_msgs/msg/Odometry.html), [`OccupancyGrid`](https://docs.ros.org/en/jazzy/p/nav_msgs/msg/OccupancyGrid.html).

### Gazebo Harmonic ve ROS entegrasyonu

13. [Gazebo Harmonic — SDF worlds](https://gazebosim.org/docs/harmonic/sdf_worlds/): SDF world, physics, plugin ve GUI.
14. [Gazebo Harmonic — Sensors](https://gazebosim.org/docs/harmonic/sensors/): sensör tanımı ve simüle ölçüm.
15. [Gazebo Harmonic — ROS 2 integration overview](https://gazebosim.org/docs/harmonic/ros2_overview/): ROS launch, `ros_gz` bridge ve model spawn yaklaşımı.
16. [`gazebosim/ros_gz`](https://github.com/gazebosim/ros_gz/tree/jazzy): Jazzy için Gazebo-ROS integration kaynak kodu ve demo'lar.

### SLAM, Nav2 ve algı

17. [`SteveMacenski/slam_toolbox`](https://github.com/SteveMacenski/slam_toolbox): SLAM Toolbox README, mapping/localization kabiliyetleri ve parametre kaynakları.
18. [SLAM Toolbox — JOSS paper](https://doi.org/10.21105/joss.02783): SLAM Toolbox'ın akademik atfı ve genel tasarımı.
19. [Nav2 documentation](https://docs.nav2.org/): Navigation2 concepts, behavior trees, planner/controller/costmap konfigürasyonu. Sürüm seçimini Jazzy ile eşleştirin.
20. [`ros-navigation/navigation2` Jazzy source](https://github.com/ros-navigation/navigation2/tree/jazzy): Nav2'nin Jazzy branch'i; ör. [`nav2_amcl`](https://github.com/ros-navigation/navigation2/tree/jazzy/nav2_amcl), [`nav2_costmap_2d`](https://github.com/ros-navigation/navigation2/tree/jazzy/nav2_costmap_2d), [`nav2_navfn_planner`](https://github.com/ros-navigation/navigation2/tree/jazzy/nav2_navfn_planner), [`nav2_regulated_pure_pursuit_controller`](https://github.com/ros-navigation/navigation2/tree/jazzy/nav2_regulated_pure_pursuit_controller).
21. [OpenCV — thresholding with `inRange`](https://docs.opencv.org/4.x/da/d97/tutorial_threshold_inRange.html): HSV aralıklarıyla renk maskesi.
22. [OpenCV — camera calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html): kamera matrisi ve lens distorsiyonu kavramları.

### Bu depodaki birincil uygulama/kanıt

- [Assignment PDF](../ISTUN_CSE412_BYM412_Simulation_Competition_EN.pdf)
- [Mimari ve ROS arayüzleri](ARCHITECTURE.md)
- [Milestone acceptance gates](ACCEPTANCE_CRITERIA.md)
- [Gereksinim izlenebilirliği](REQUIREMENTS.md)
- [Test planı ve scoring ölçütleri](TEST_PLAN.md)
- [Reproducibility / image provenance](REPRODUCIBILITY.md)
- [Tarihli geliştirme ve kabul durumu](STATUS.md)
- [M12.1 canlı regression raporu](LIVE_COMPETITION_REGRESSION.md)
- [Robot/SDF/bridge](../ros2_ws/src/pushing_description/urdf/pusher.urdf.xacro), [world](../ros2_ws/src/pushing_simulation/worlds/competition.sdf), [Nav2 config](../ros2_ws/src/pushing_navigation/config/nav2.yaml), [SLAM config](../ros2_ws/src/pushing_navigation/config/slam.yaml), [vision](../ros2_ws/src/pushing_perception/pushing_perception_core/vision.py), [mission](../ros2_ws/src/pushing_mission/scripts/cube_mission), [geometry](../ros2_ws/src/pushing_mission/pushing_mission_core/arena.py), [evaluator](../tests/competition_runtime.py).
