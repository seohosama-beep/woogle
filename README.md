# 강달콤 (KANG DALCOM WALLPAPER) — made by SeohoKang

갤럭시 Z 폴드8 원클릭 노광고 배경화면 앱 · **NO ADS**

- 오리지널 캔버스 배경화면 12종 (에너지 웨이브, 사이버 네온, 서울 야경, 별사탕, 레트로 픽셀, 별사탕 갤럭시, 벚꽃 네온, 골든 드래곤, 골드 미니멀, 딥 오션, 선셋 리지, 코드 레인) + 내 사진(짱구·드래곤볼 등 갤러리 사진 불러와 폴드8 비율 크롭)
- 홈 화면 / 잠금 화면 / 홈+잠금 한 번에 적용 (Android `WallpaperManager`)
- 커버 화면 1080×2520, 메인 화면 2184×1968
- 광고·결제·인터넷 권한 0개 (권한은 `SET_WALLPAPER` 하나뿐)

## 빌드

GitHub Actions (`.github/workflows/build-apk.yml`) 가 푸시마다 `gradle assembleDebug` 로 APK를 만들어
`kangdalcom-apk` 아티팩트와 Release(`v1.0`)에 `kangdalcom-v1.0.apk` / `강달콤-v1.0.apk` 를 올립니다.

로컬 빌드: `gradle assembleDebug` → `app/build/outputs/apk/debug/app-debug.apk`

---

> 이 브랜치(`kangdalcom-wallpaper`)는 `seohosama-beep/woogle` 저장소에 별도 브랜치로 올린 강달콤 앱 소스입니다.
