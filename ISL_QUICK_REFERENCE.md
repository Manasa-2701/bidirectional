# 🙏 ISL Converter - Quick Reference Card

## Start Commands

```bash
# Start Backend
cd backend && python enhanced_app.py

# Run Tests
cd backend && python demo_isl_converter.py

# Start Frontend
cd frontend && npm start
```

## API Quick Test

```bash
# Convert text to ISL
curl -X POST http://localhost:5000/convert_text_to_gifs \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello, how are you?", "dataset_type": "ISL"}'

# Get ISL words
curl http://localhost:5000/get_isl_words

# Health check
curl http://localhost:5000/health
```

## Python Usage

```python
from isl_text_to_sign import isl_converter

# Convert text
result = isl_converter.convert_text_to_signs("Hello!")
print(f"Signs: {result['total_signs']}")

# Search words
results = isl_converter.search_word("hello", limit=5)

# Get word info
info = isl_converter.get_sign_info("hello")
```

## Key Files

| File | Purpose |
|------|---------|
| `backend/isl_text_to_sign.py` | ISL converter |
| `backend/enhanced_app.py` | Flask API |
| `backend/demo_isl_converter.py` | Test suite |
| `frontend/src/VideoCall.js` | Frontend UI |

## Dataset Stats

- **Total Signs**: 509
- **Path**: `C:\Users\LENOVO\Desktop\Dataset\gifs isl`
- **Categories**: Greetings, Pronouns, Family, Colors

## ISL Grammar

**Word Order**: Time → Question → Subject → Object → Verb  
**Example**: "I want to eat food tomorrow" → "tomorrow food I eat want"

## Quick Checks

```bash
# Check if ISL converter loaded
grep "Available ISL Signs" backend_output.log

# Count GIF files
dir "C:\Users\LENOVO\Desktop\Dataset\gifs isl\*.gif" /b | find /c ".gif"

# Test specific word
curl "http://localhost:5000/search_words?q=hello&dataset_type=ISL"
```

## Common Issues

| Issue | Solution |
|-------|----------|
| No signs loaded | Check dataset path exists |
| Import error | Restart backend server |
| No signs found | Check `/get_isl_words` for available vocabulary |

## Success Indicators

✅ Console shows "🙏 Available ISL Signs: 509"  
✅ API returns `"dataset_type": "ISL"`  
✅ Demo script completes without errors  
✅ Frontend displays GIFs in ISL mode  

---

**Status**: ✅ Ready  
**Date**: Oct 11, 2025









