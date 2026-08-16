# PURE-JADE v0.3 运行与验证手册

## P0 无网络验证

```powershell
$env:PYTHONPATH = "G:\university\璞玉项目\Pj v0.3\src"
G:\python\python.exe -m compileall -q src tests
G:\python\python.exe -m unittest discover -s tests -v
G:\python\python.exe -m pure_jade.interfaces.cli replay --fixture all
```

## 规则模式单轮

```powershell
G:\python\python.exe -m pure_jade.interfaces.cli run-turn `
  --conversation-id local_case_001 `
  --message "最近有点说不上来的不对劲。" `
  --profile rules_only
```

## v0.2.6 冻结基线回放

```powershell
G:\python\python.exe -m pure_jade.interfaces.cli legacy-v026 `
  --record examples\conversation-record-v0.2.1.json `
  --output-dir reports\legacy_validation `
  --run-id baseline_smoke
```

此命令默认 `strategy=rules`、`behavior=mock`、`skip-evaluation`，不读取真实 API key，也不调用网络。

## FastAPI

```powershell
G:\python\python.exe -m uvicorn pure_jade.interfaces.api.app:app --host 127.0.0.1 --port 8000
```

API route 只做请求校验和错误映射；业务逻辑仍由 `PipelineService` 执行。
