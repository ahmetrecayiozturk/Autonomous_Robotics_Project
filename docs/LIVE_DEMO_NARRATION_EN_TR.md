# Nine-minute live demonstration script

**Video language** English. Turkish translations are rehearsal aids. Replace every name and contribution placeholder with a verified personal detail. All three students appear on camera at the beginning.

## Recording and edit plan

Record the introduction, the live SLAM survey and map save, and the standalone Nav2 and camera demonstration as separate takes. Use the short selections below and label edits in the preparation footage. Start the competition take from a freshly launched official world and keep the official run continuous at normal speed from START through the terminal outcome. Keep the genuine hostname, Gazebo, RViz and RGB window visible. The timestamps are editing cues. Read motion-specific explanations when the corresponding action is visible. Fill any remaining seconds with the live picture and sound.

| Video time | Voice | Picture |
| --- | --- | --- |
| 00:00–00:30 | Students 1, 2, 3, ten seconds each | On-camera introduction |
| 00:30–00:49 | Student 1 | Edited live SLAM, updated map and separate save confirmation |
| 00:49–01:05 | Student 1 | Edited Nav2 plan, opening traversal and RGB overlay |
| 01:05–03:00 | Student 1 | Continuous competition, READY and START followed by autonomous activity |
| 03:00–06:00 | Student 2 | Same continuous mission, vision, clearance and pushing |
| 06:00–End of run | Student 3 | Same continuous mission, recovery strategy and delivery scoring |
| End of run–09:00 | Student 3 | Final status and independent outcome |

The historical five accepted runs took 435.897–454.828 seconds of wall time. The current recording has its own timing and score. If a run needs the full budget, trim or shorten only the pre-start edits and closing to fit the planned nine minutes. Keep the complete official run visible. The assignment permits an overall 5–10 minute export.

## 00:00–00:30 · On-camera introduction

**Student 1 · EN**

“Hello, I am [STUDENT 1 FULL NAME]. My contribution was [VERIFIED INDIVIDUAL CONTRIBUTION]. This is our Autonomous Object-Pushing Challenge for Istanbul Health and Technology University's Robotics course.”

**TR**

“Merhaba, ben [ÖĞRENCİ 1 ADI SOYADI]. Katkım [DOĞRULANMIŞ BİREYSEL KATKI] oldu. Bu çalışma İstanbul Sağlık ve Teknoloji Üniversitesi Robotik dersi için hazırladığımız Otonom Nesne İtme Yarışması projesi.”

**Student 2 · EN**

“I'm [STUDENT 2 FULL NAME]. I worked on [VERIFIED INDIVIDUAL CONTRIBUTION]. Our robot has eight minutes to push each cube fully into its matching zone.”

**TR**

“Ben [ÖĞRENCİ 2 ADI SOYADI]. [DOĞRULANMIŞ BİREYSEL KATKI] üzerinde çalıştım. Robotumuzun her küpü kendi hedef alanına tamamen itmesi için sekiz dakikası var.”

**Student 3 · EN**

“I'm [STUDENT 3 FULL NAME]. I contributed [VERIFIED INDIVIDUAL CONTRIBUTION]. We'll show live mapping, autonomous navigation, and a complete competition run.”

**TR**

“Ben [ÖĞRENCİ 3 ADI SOYADI]. [DOĞRULANMIŞ BİREYSEL KATKI] ile katkıda bulundum. Canlı haritalamayı, otonom seyrüseferi ve tam yarışma koşusunu göstereceğiz.”

Before filming the technical takes, run in Terminal A:

```bash
cd /home/kehan/Projects/roboticProject
export PUSHING_BACKEND=docker
hostname
scripts/project doctor
scripts/project build
scripts/project stop
TAG=$(date +%Y%m%d-%H%M%S)
```

## 00:30–01:05 · Student 1 · SLAM, Nav2 and RGB

**00:30–00:49 · EN**

“Gazebo is on the left and RViz is on the right. SLAM Toolbox builds this grid from real simulated LiDAR and odometry as the robot explores. An early export clipped the eastern wall. We pinned the upstream Jazzy raster fix and tested the export again. Here we save the live map as a PGM and YAML pair.”

**TR**

“Solda Gazebo, sağda RViz var. Robot keşif yaparken SLAM Toolbox, simülasyondan gelen gerçek LiDAR ve odometri verileriyle bu ızgarayı oluşturuyor. İlk dışa aktarımlardan birinde doğu duvarı kesilmişti. Jazzy için yayımlanan ızgara düzeltmesini belirli bir sürüme sabitleyip dışa aktarımı yeniden sınadık. Burada canlı haritayı PGM ve YAML dosyaları olarak kaydediyoruz.”

Film the real survey and use short excerpts from exploration and save confirmation:

```bash
MAP_SESSION="live-map-$TAG"
scripts/demo start mapping "$MAP_SESSION"
scripts/demo layout "$MAP_SESSION"
scripts/project explore --trajectory ".runtime/live-demo/$MAP_SESSION/survey.csv"
scripts/project save-map ".runtime/live-demo/$MAP_SESSION/arena"
ls -lh ".runtime/live-demo/$MAP_SESSION"/arena.{pgm,yaml}
scripts/project stop
```

**00:49–01:05 · EN**

“AMCL localizes the robot on the validated map. We send a Nav2 goal to a safe staging point, then a second goal through both wall openings. The RGB view shows the detected cube contour, forward distance and confidence.”

**TR**

“AMCL, robotun konumunu doğrulanmış harita üzerinde hesaplıyor. Nav2'ye önce güvenli hazırlık noktasını, ardından iki duvar açıklığından geçen ikinci hedefi gönderiyoruz. RGB görünümünde algılanan küpün dış çizgisi, öne doğru mesafesi ve güven değeri var.”

Film the navigation demonstration separately. Send the second goal after the first succeeds:

```bash
NAV_SESSION="live-nav-$TAG"
scripts/demo start navigation "$NAV_SESSION"
scripts/demo layout "$NAV_SESSION"
scripts/project exec timeout 20s bash -c \
  'until ros2 lifecycle get /bt_navigator 2>/dev/null | grep -Fx "active [3]"; do sleep .3; done'
scripts/project exec timeout 15s ros2 topic echo /amcl_pose --once --field header.frame_id
scripts/project exec ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 0.05, y: 1.01}, orientation: {w: 1.0}}}}' --feedback
scripts/project exec ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 4.72, y: 1.06}, orientation: {w: 1.0}}}}' --feedback
scripts/project stop
```

## 01:05–03:00 · Student 1 · Official start and first route

**01:05–01:44 · EN**

“We have loaded a fresh world for the competition. The 202 by 136 cell map used here came from the accepted LiDAR survey, with three centimeters per cell. AMCL starts at the official starting pose, and the clock in the terminal starts counting when we request the mission. The terminal also shows this computer's hostname, the controller state and its delivery count. An independent process checks the initial conditions before the start request. From this point, the robot chooses its own goals and commands.”

**TR**

“Yarışma için temiz bir dünya açtık. Burada kullanılan 202'ye 136 hücrelik harita, kabul edilen LiDAR keşfinden elde edildi ve her hücre üç santimetre. AMCL resmî başlangıç pozundan başlıyor. Terminaldeki görev süresi görevi başlattığımızda işlemeye başlıyor. Terminalde ayrıca bu bilgisayarın ana makine adı, kontrolcü durumu ve teslimat sayısı var. Bağımsız bir süreç, başlatma isteğinden önce başlangıç koşullarını denetliyor. Bu noktadan sonra robot kendi hedeflerini ve komutlarını seçiyor.”

Prepare Terminal A:

```bash
RUN="live-competition-$TAG"
scripts/demo start competition "$RUN"
```

Show the dedicated status in Terminal B:

```bash
cd /home/kehan/Projects/roboticProject
scripts/demo status
```

In Terminal A, tile the windows. Start recording before sending the one trigger. Terminal B should show READY and 0/3.

```bash
scripts/demo layout "$RUN"
scripts/project trial "$RUN"
```

**01:44–02:22 · EN**

“The arena measures six by four meters. The robot has a differential drive and a fixed front pusher. The colored squares on the floor are target markings. The cubes move only when the robot makes physical contact. In the overhead view you can see that the two openings are offset. A useful approach must make room for the robot and its pusher as well as the cube. Our accepted mission starts with green so it can clear the shared west lane for the later routes.”

**TR**

“Arena altıya dört metre. Robot diferansiyel sürüş ve sabit ön itici kullanıyor. Zemindeki renkli kareler hedef işaretleri. Küpler robot fiziksel temas kurduğunda hareket ediyor. Üstten görünümde iki açıklığın aynı hizada olmadığını görebilirsiniz. Yaklaşımda küple birlikte robota ve iticiye de alan bırakmak gerekiyor. Kabul edilen görev, sonraki rotalara yer açmak için ortak batı koridorundaki yeşil küple başlıyor.”

**02:22–03:00 · EN**

“RViz shows the robot pose and the plan when Nav2 is driving to an approach. The pre-push marker is a goal that the mission generates from a camera estimate and a clearance check. Once Nav2 finishes, the controller takes ownership for low-speed alignment and pushing. During the run, watch the state and the segment number change. I will leave the picture open through the next transition.”

**TR**

“Nav2 bir yaklaşım noktasına giderken RViz robot pozunu ve planı gösteriyor. İtme öncesi işaret, görevin kamera tahmini ve boşluk denetimiyle oluşturduğu hedef. Nav2 bitince kontrolcü düşük hızlı hizalama ve itme için komut yetkisini alıyor. Koşu boyunca durumun ve segment numarasının değişimini izleyin. Bir sonraki geçişi de ekranda bırakalım.”

## 03:00–06:00 · Student 2 · Camera, clearance and physical contact

**03:00–03:45 · EN**

“The LiDAR scans at twenty-five centimeters. The cubes stand eighteen centimeters tall. That lets SLAM map the structure before the competition, and it creates an important blind spot for navigation. In an early return test, the robot contacted the green cube because the scan passed above it. A west staging waypoint fixed that test route. The full mission uses camera-derived estimates to reserve space around other cubes, along with the fixed arena constraints.”

**TR**

“LiDAR yirmi beş santimetre yükseklikte tarıyor. Küpler on sekiz santimetre yüksekliğinde. Böylece SLAM yarışmadan önce yapıyı haritalayabiliyor ve seyrüsefer için önemli bir kör nokta oluşuyor. Erken bir dönüş denemesinde tarama küpün üstünden geçtiği için robot yeşil küpe temas etti. Batıda bir hazırlık noktası o test rotasını düzeltti. Tam görev, sabit arena kısıtlarına ek olarak diğer küplerin çevresinde boşluk bırakmak için kamera tahminlerinden yararlanıyor.”

**03:45–04:28 · EN**

“The RGB pane is the robot's own forward camera with the live detector output. We segment the cube colors in HSV, including both ends of the red hue range. Contour shape and the known cube size help distinguish an upright cube from a flat target. Calibration and the camera transform project a detection into the robot and map frames. At this angle a cube may disappear from the live view. A label returns when the detector can form a fresh observation.”

**TR**

“RGB paneli, robotun ileriye bakan kendi kamerası ve canlı algılayıcı çıktısı. Küp renklerini HSV uzayında ayırıyoruz ve kırmızı ton aralığının iki ucunu da kapsıyoruz. Kontur şekli ve bilinen küp boyutu, dik duran küpü düz hedef işaretinden ayırmaya yardım ediyor. Kalibrasyon ve kamera dönüşümü, algılamayı robot ve harita koordinatlarına aktarıyor. Bu açıda küp canlı görüntüden çıkabilir. Algılayıcı yeni bir gözlem oluşturunca etiket yeniden görünür.”

**04:28–05:15 · EN**

“Near contact, the pusher and camera angle can hide the cube. We found that a sustained close-range estimate was unreliable. The controller limits the distance of each push, then retreats and uses a fresh image before correcting the next step. Watch the physical cube move in Gazebo, then look for the return of its RGB contour. A small retreat gives the camera enough perspective to estimate the cube again.”

**TR**

“Temasa yakın konumda itici ve kamera açısı küpü gizleyebiliyor. Yakın mesafede kesintisiz tahminin güvenilir olmadığını gördük. Kontrolcü her itmenin mesafesini sınırlandırıyor, ardından geri çekilip bir sonraki düzeltmeden önce yeni bir görüntü kullanıyor. Gazebo'da fiziksel küpün hareketini, sonra da RGB konturunun yeniden görünmesini izleyin. Kısa bir geri çekilme kameraya yeniden tahmin için yeterli görüş sağlıyor.”

**05:15–06:00 · EN**

“A second issue appeared when the robot tried to attain the final heading of a pre-push pose near a wall. Our accepted approach lets Nav2 finish at the position first. A separate bounded alignment checks clearance before contact. This also separates command ownership. Only one source drives the robot at a time. The velocity guard enforces the assignment's limits of zero point eight meters per second and one point five radians per second.”

**TR**

“İkinci bir sorun robot duvara yakın bir itme öncesi pozda son yönelime ulaşmaya çalışırken ortaya çıktı. Kabul edilen yaklaşım Nav2'nin önce konuma ulaşarak eylemi bitirmesini sağlıyor. Temastan önce sınırlı ayrı bir hizalama boşluğu kontrol ediyor. Böylece komut yetkisi de ayrılıyor. Robotu aynı anda tek bir kaynak sürüyor. Hız denetleyicisi ödevin saniyede 0,8 metre ve saniyede 1,5 radyan sınırlarını uyguluyor.”

## 06:00–09:00 · Student 3 · Corrections, evaluation and result

**06:00–06:45 · EN**

“Early full runs showed a second routing problem: cubes could rotate and drift on diagonal pushes. Some trials reached two deliveries before the timer expired. We kept those records and switched to more reliable staged pushes, with new camera checks between segments. The robot can approach from a different side when the route changes. The current stage and any recovery attempts are visible in the terminal. Hands stay off the robot throughout this timed run.”

**TR**

“İlk tam koşular ikinci bir rota sorununu gösterdi. Küpler çapraz itmelerde dönebiliyor ve doğrultudan sapabiliyordu. Bazı denemeler süre dolmadan iki teslimata ulaştı. Bu kayıtları sakladık ve segmentler arasında yeni kamera kontrolleriyle daha güvenilir kademeli itmelere geçtik. Rota değiştiğinde robot küpe başka bir yönden yaklaşabiliyor. O anki durum ve varsa kurtarma denemeleri terminalde görünür. Süreli koşu boyunca robota elle müdahale etmiyoruz.”

**06:45–07:30 · EN**

“The mission estimates placement from the camera. The competition evaluator independently reads Gazebo poses and measures the footprint after the robot retreats. A rotated cube can have its center inside the square while one corner crosses the edge. The evaluator checks the complete footprint against the matching zone and records the time when placement remains valid. The mission receives no pose or delivery feedback from that measurement.”

**TR**

“Görev yerleşimi kamera ile tahmin ediyor. Yarışma değerlendiricisi Gazebo pozlarını bağımsız olarak okuyor ve robot geri çekildikten sonra küpün taban alanını ölçüyor. Dönmüş bir küpün merkezi kare içinde kalırken bir köşesi sınırı aşabilir. Değerlendirici tabanın tamamını eşleşen hedefe göre kontrol ediyor ve yerleşimin geçerli kaldığı zamanı kaydediyor. Görev bu ölçümden poz ya da teslimat geri bildirimi almıyor.”

**07:30–Son durum / terminal outcome · EN**

“Across five independent tests of the accepted revision, all five delivered three cubes within the eight-minute limit. Those measurements are historical. We are now watching this run's own result. The simulation timer counts simulated time, and the wall timer measures real elapsed time after START. Watch the cube and the clearance around it after the final retreat, then read the score from the independent evaluation.”

**TR**

“Kabul edilen sürümün beş bağımsız testinde de üç küp sekiz dakika içinde teslim edildi. Bunlar geçmiş ölçümler. Şu anda bu koşunun kendi sonucunu izliyoruz. Simülasyon sayacı simüle edilen zamanı, duvar saati ise START sonrasında gerçekten geçen zamanı ölçüyor. Son geri çekilmeden sonra küpü ve etrafındaki boşluğu izleyip bağımsız değerlendirmedeki skoru okuyun.”

After the official trial returns, show the actual independent summary. Wait briefly for a readable final shot and then stop:

```bash
cat "artifacts/results/$RUN/summary.json"
scripts/project stop
```

**Son durum–09:00 / closing · EN**

“The evaluator recorded [ACTUAL SCORE] out of three in [ACTUAL SIMULATED SECONDS] simulation seconds and [ACTUAL WALL SECONDS] elapsed seconds. The final controller state was [ACTUAL TERMINAL STATE]. Thank you for watching.”

**TR**

“Değerlendirici [GERÇEK SİMÜLASYON SÜRESİ] simülasyon saniyesi ve [GERÇEK DUVAR SAATİ SÜRESİ] saniyede üçte [GERÇEK SKOR] kaydetti. Kontrolcünün son durumu [TERMİNALDEKİ GERÇEK SON DURUM] oldu. İzlediğiniz için teşekkürler.”

## Evidence for rehearsal

- [Recorded problems and fixes from M03 through M08](STATUS.md)
- [Five-run independent acceptance audit](../artifacts/results/m08-final-acceptance.json)
- Historical continuous GUI recording retained locally as `artifacts/videos/m08-official-gui-05.mp4`
- [Historical GUI run score](../artifacts/results/m08-official-gui-05/summary.json)
