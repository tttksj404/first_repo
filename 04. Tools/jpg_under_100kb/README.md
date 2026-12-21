# JPG 100KB 이하 변환기

macOS 기본 도구 `sips`를 사용해 JPG/JPEG를 **100,000바이트 미만**의 JPG로 변환합니다.
인터넷 업로드 없이 로컬에서만 처리하며, 원본 파일은 수정하지 않습니다.

## 실행

Finder에서 `run_jpg_under_100kb.command`를 더블클릭하면 파일 선택 창이 열립니다.
JPG/JPEG 파일을 그 `.command` 파일 위로 끌어놓아도 바로 변환됩니다.

파일 선택 창을 열려면:

```bash
python3 "04. Tools/jpg_under_100kb/jpg_under_100kb.py"
```

터미널에서 바로 처리하려면:

```bash
python3 "04. Tools/jpg_under_100kb/jpg_under_100kb.py" photo.jpg
```

결과는 원본 폴더에 `photo_under_100kb.jpg`로 저장됩니다. 여러 파일도 한 번에 처리할 수 있습니다.

```bash
python3 "04. Tools/jpg_under_100kb/jpg_under_100kb.py" *.jpg *.jpeg
```
