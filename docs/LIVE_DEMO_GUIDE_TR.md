# Canlı gösterim ve ekran kaydı

CSE412 / BYM412 için bu akış, kabul edilen ROS 2 Jazzy ve Gazebo Harmonic uygulamasını kullanır. Gösterim için açılan Gazebo, RViz, RGB ve durum pencereleri ayrı izleyicilerdir. Video için [dokuz dakikalık İngilizce metni ve Türkçe karşılığını](LIVE_DEMO_NARRATION_EN_TR.md) kullanın.

## 1. Hazırlık ve tanılama

Komutları aynı X11 masaüstündeki terminallerden çalıştırın. Terminal A derleme, gösterim ve görev başlatma içindir. Terminal B kayıt sırasında ekranda kalacak görev durumu içindir. Her terminalde önce proje köküne geçin. Derlemeyi ve tanılamayı kayıttan önce tamamlayın.

```bash
cd /home/kehan/Projects/roboticProject
export PUSHING_BACKEND=docker
hostname
scripts/project doctor
scripts/project build
scripts/project stop
TAG=$(date +%Y%m%d-%H%M%S)
printf 'Gösterim etiketi %s\n' "$TAG"
```

İzolasyon ayarları ROS alanı `74` ve Gazebo bölümü `istun_object_pushing_412` değerleridir. `stop` yalnızca proje oturumunu ve ona ait konteyneri kapatır. Her aşamadan önce önceki aşamayı kapatın. Böylece resmî robot ve küp konumlarıyla temiz bir dünya açılır. Yeni bir deneme için yeni `TAG` seçin. Aynı oturum adı kullanılırsa başlatıcı ayrı bir hata verir. Adı yalnızca ASCII harfler, rakamlar, tire ve alt çizgiyle oluşturun. Aşağıdaki komutlarda `TAG` ve `RUN` değerlerini kullanmak için Terminal A’yı açık tutun.

## 2. Canlı SLAM ve haritanın ayrı kaydı

Terminal A'da:

```bash
MAP_SESSION="live-map-$TAG"
scripts/demo start mapping "$MAP_SESSION"
scripts/demo layout "$MAP_SESSION"
scripts/project explore --trajectory ".runtime/live-demo/$MAP_SESSION/survey.csv"
scripts/project save-map ".runtime/live-demo/$MAP_SESSION/arena"
ls -lh ".runtime/live-demo/$MAP_SESSION"/arena.{pgm,yaml}
scripts/project stop
```

RViz'de lazer noktalarını, duvarların oluşmasını, iki açıklığı ve gelişen doluluk ızgarasını gösterin. Keşif programı geçerli SLAM dönüşümünü bekler ve 18 gözlem noktasını dolaşır. Haritayı `Survey finished and the live occupancy grid has updated.` satırından sonra kaydedin. Kaydı doğrulamak için iki dosyayı ekranda gösterin. Bu çıktı bir gösterim kopyasıdır. Nav2 ve yarışma aşamaları kabul edilmiş `ros2_ws/src/pushing_navigation/maps/competition.{pgm,yaml}` çiftini kullanır.

## 3. Nav2 ve RGB algılama

Terminal A'da temiz oturumu açın:

```bash
NAV_SESSION="live-nav-$TAG"
scripts/demo start navigation "$NAV_SESSION"
scripts/demo layout "$NAV_SESSION"
scripts/project exec timeout 20s bash -c \
  'until ros2 lifecycle get /bt_navigator 2>/dev/null | grep -Fx "active [3]"; do sleep .3; done'
scripts/project exec timeout 15s ros2 topic echo /amcl_pose --once --field header.frame_id
```

Sırasıyla `active [3]` ve `map` değerlerini gördüğünüzde hedefleri gönderin. Zaman aşımı olursa hazır olma komutunu tekrarlayın ve `.runtime/live-demo/$NAV_SESSION/launch.log` dosyasını kontrol edin.

```bash
scripts/project exec ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 0.05, y: 1.01}, orientation: {w: 1.0}}}}' --feedback
```

İlk hedef batıdaki güvenli hazırlık noktasıdır. İlk eylem için `Goal finished with status: SUCCEEDED` satırını gördükten sonra iki açıklığı geçen hedefi gönderin.

```bash
scripts/project exec ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 4.72, y: 1.06}, orientation: {w: 1.0}}}}' --feedback
```

RViz'de Nav2 planını, Gazebo'da geçişi ve RGB penceresinde kameranın geçerli görüşünü gösterin. Görüş alanına bir küp girdiğinde kontur ve etikette renk, öne doğru mesafe ve güven değeri görünür. Başlangıçta mavi küp kameranın önündedir. Kamera verisi gereken süre boyunca gelmezse önizleme bekleme ekranına döner. RGB penceresini kapattıysanız aynı oturumda aşağıdaki komutla yeniden açabilirsiniz. Pencere zaten açıksa komut mevcut önizlemeyi bildirir.

```bash
scripts/demo camera
```

Navigation kaydını bitirip Terminal A'dan yarışma öncesi projeyi durdurun:

```bash
scripts/project stop
```

## 4. Görüntü düzeni ve terminal

- Kayıt için 1920 × 1080 çözünürlükte tek bir monitör kullanın. `scripts/demo layout OTURUM_ADI` yeni Gazebo penceresini sola, RViz'i sağa ve varsa RGB penceresini RViz'in altına yerleştirir. Varsayılan birincil monitördür. Başka bir X11 monitörü için `xrandr --listactivemonitors` çıktısındaki adı `--monitor` ile verin.
- Bir ekran yöneticisi otomatik konumlandırmayı sınırlandırırsa üç pencereyi aynı düzene manuel sürükleyin. Terminal B'ye sol altta yer açın. Gazebo için üstten arena kadrajı hazır gelir. Gerekirse fare tekeriyle **yalnızca görünümün** uzaklığını ayarlayın. Dört dış duvarın, üç küpün, üç hedefin ve iki açıklığın kadrajda kaldığını kontrol edin.
- Terminal B'de görev durumunu açınca `layout` komutunu tekrar çalıştırın. Terminal uygulaması özel pencere başlığını kullanırsa düzenleyici onu sol alta yerleştirir. Aksi halde pencereyi manuel yerleştirin. Terminal yazısını `Ctrl` ve `+` ile büyütün. Dört satırın tamamı görünmeli.
- OBS veya tercih ettiğiniz ekran kaydedicide yalnızca ayırdığınız ekranı seçin, kısa önizlemeyle mikrofonu doğrulayın ve bildirimleri kapatın. Açılışta üç öğrenci de kamerada gerçek adını ve doğrulanmış katkısını söyler. Kayda sistem kimlik bilgileri, özel bildirimler veya ilgisiz ekranlar girmemeli. Yarışma sırasında gerçek ana makine adı okunur kalmalı.
- Proje dışı pencereler görünmemeli. Alıştırma için yalıtılmış X11 ekranı kullanılabilir. Bu kurulumda `scripts/private-display start` çalıştırın ve pencere açan komutları `scripts/private-display exec` ile çağırın. Kayıttan sonra önce `scripts/project stop`, ardından `scripts/private-display stop` çalıştırın. Öğrenci anlatımıyla aynı ekranda kolay kayıt için ana X11 masaüstü uygundur.

## 5. Tam otonom yarışma

Terminal A:

```bash
RUN="live-competition-$TAG"
scripts/demo start competition "$RUN"
```

Terminal B:

```bash
cd /home/kehan/Projects/roboticProject
scripts/demo status
```

Terminal A'ya dönün. Pencereler yerleşince ekran kaydını başlatın. READY durumunda süre 0,0 saniye ve teslimat sayısı 0/3 olmalıdır. Uygulama READY durumundan sonra başlatma isteğini en fazla 180 saniye bekler. Kaydediciyi ve mikrofonu önceden hazırlayın.

```bash
scripts/demo layout "$RUN"
# READY göründüğünde ve ekran kaydı başladıktan sonra bir kez çalıştırın.
scripts/project trial "$RUN"
```

`trial` önce bağımsız değerlendiriciyi açar. Değerlendirici resmî başlangıcı doğruladıktan sonra komut bir kez otomatik başlatma isteği gönderir. Önceki aşamadaki Nav2 hedeflerini, elle sürüşü, RViz hedeflerini ve simülatör kontrollerini yarışma sırasında kullanmayın. Robot gözlem, yaklaşma, hizalanma, fiziksel itme ve geri çekilmeyi kendi yönetir.

Terminal B durum, renk, segment, iki görev süresi, kontrolcünün kamera tabanlı teslimat sayısı ve kurtarma sayısını gösterir. Süreler START anına göre ölçülür ve son durumda dondurulur. Tam sonuç için Terminal A'da değerlendiricinin bitmesini bekleyin. Bağımsız sonuç, robot geri çekildikten sonra döndürülmüş küp ayak izinin tamamını doğru hedef içinde kontrol eder.

```bash
cat "artifacts/results/$RUN/summary.json"
# Son kare ve skor kayda alındıktan sonra çalıştırın.
scripts/project stop
```

Her deneme için yeni bir ad kullanın. Bu komutlar videoyu başlatmaz. OBS kaydını siz başlatıp durdurursunuz. Yüz ve anlatım kayıtlarını SLAM/Nav2 kesitleri ve kesintisiz yarışma görüntüsüyle birleştirin. Teslim videosunu 5–10 dakika aralığında dışa aktarın ve gönderilecek gerçek bağlantıyı ekip olarak doğrulayın.

## Kayıtta kullanılabilecek gerçek bulgular

| Gösterilecek nokta | Kaynak |
| --- | --- |
| İlk SLAM ızgarasında kaybolan doğu duvarı ve Jazzy Karto düzeltmesi | [M03 kayıtları](STATUS.md#m03-live-slam-mapping) |
| İlk dönüşte LiDAR'ın görmediği yeşil küpe temas ve güvenli hazırlık noktası | [Geliştirme ve kabul kayıtları](STATUS.md) |
| Kamera pusher'a yakınken küp görünümünü kaybedince kısa itme, geri çekilme ve yeniden gözlem | [İtme uygulaması ve denemeler](STATUS.md) |
| Kabul edilmiş GUI koşusunda 3/3 teslimat, 437,714 simülasyon ve 442,263 duvar saati saniyesi | [Bağımsız sonuç](../artifacts/results/m08-official-gui-05/summary.json) |
| Son sürümün beş bağımsız koşusu ve saklanan geliştirme başarısızlıkları | [M08 kabul kaydı](../artifacts/results/m08-final-acceptance.json) |


## M12.1 canlı yarışma denetimi

`READY` durumunu gördükten sonra başlatma komutunu 180 saniye içinde verin. Daha önce kullanılmış bir oturum adını tekrar kullanacaksanız yeni bir zaman etiketi üretin. Geçici veri kesintisinde kontrolcü sıfır hız komutu gönderip taze sensör ve TF verisini bekler. Kesinti sürerse görevi güvenli biçimde durdurur. Ayrıntılı karşılaştırma ve test sonuçları için [M12.1 incelemesine](LIVE_COMPETITION_REGRESSION.md) bakın.

Tam M12.1 doğrulaması, X11 özel ekranında [bağımsız PASS sonucu](../artifacts/results/m12-1-confirmation-gui-20261213-162749/summary.json) ve 3/3 teslimatla tamamlandı. Aynı görüntüleme düzenini açmak için:

```bash
scripts/project stop
scripts/private-display start
RUN="live-competition-$(date +%Y%m%d-%H%M%S)"
scripts/private-display exec scripts/demo start competition "$RUN"
scripts/private-display exec scripts/demo status-window &
scripts/private-display exec scripts/demo layout "$RUN"
# READY ve 0/3 görüldüğünde bir kez çalıştırın.
scripts/project trial "$RUN"
cat "artifacts/results/$RUN/summary.json"
scripts/demo stop
scripts/private-display stop
```

Görüntüleri kendi X11 masaüstünüzde açmak için aynı üç pencere komutunu `scripts/private-display exec` ön eki olmadan çalıştırın. `status-window` mevcut durum komutunu GTK/VTE terminalinde açar. Normal bir terminalde `scripts/demo status` da kullanılabilir.
