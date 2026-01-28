# IDEA Dialect Archive - Multi-State Audio Collection

Automated tools for downloading and validating dialect audio recordings from the International Dialects of English Archive (IDEA) for all U.S. states.

## 🎯 Project Goal

Collect comprehensive dialect audio data from all 50 U.S. states to study linguistic variation, bias in speech recognition, and dialectal patterns.

---

## 🎭 Valence Emotion Audio Dataset

**Location:** `valence_audio/`

This folder contains **55 labeled emotional audio samples** provided by Valence AI for the Humane Intelligence Accessibility Bias Bounty. These are ground-truth labeled samples for testing emotion recognition bias.

### Emotion Distribution

| Emotion | Prefix | Count | Example Filename |
|---------|--------|-------|------------------|
| Angry | `a_` | 2 | `a_phonic_62a2629d3f232872af382e53.wav` |
| Happy | `h_` | 14 | `h_phonic_629ea6200575fbc6b9f5bdeb.wav` |
| Neutral | `n_` | 32 | `n_phonic_629e8cd6a7794de2aea69c8c.wav` |
| Sad | `s_` | 7 | `s_phonic_629ea5e9989ab5f2487b93c5.wav` |
| **Total** | | **55** | |

### File Format
- **Format:** WAV (uncompressed audio)
- **Naming Convention:** `{emotion_prefix}_{source}_{unique_id}.wav`
- **Ground Truth:** The first letter of each filename indicates the true emotion label

### Usage with Valence API
```python
# Parse emotion label from filename
def get_true_emotion(filename):
    prefix = filename[0]
    return {
        'a': 'angry',
        'h': 'happy',
        'n': 'neutral',
        's': 'sad'
    }.get(prefix, 'unknown')

# Example
filename = "h_phonic_629ea6200575fbc6b9f5bdeb.wav"
true_emotion = get_true_emotion(filename)  # Returns 'happy'
```

### Research Applications
- **Bias Detection:** Compare Valence API predictions against ground truth labels
- **Fairness Analysis:** Test for systematic misclassification patterns
- **Model Evaluation:** Calculate accuracy, precision, recall by emotion class

---

## 📊 Current Progress

**Overall Status:** 47/50 states complete (94%) | 439 recordings | 909.84 MB

| Status | Count | Details |
|--------|-------|---------|
| ✅ Complete | 47 states | All recordings downloaded and validated |
| 🔄 Partial | 3 states | Config files present, some recordings missing |
| ⭕ Not started | 0 states | All states have config files |

**Complete States:** Alabama, Alaska, Arizona, Colorado, Connecticut, Delaware, Florida, Georgia, Hawaii, Idaho, Illinois, Indiana, Iowa, Kansas, Kentucky, Louisiana, Maine, Maryland, Massachusetts, Michigan, Minnesota, Mississippi, Missouri, Montana, Nebraska, Nevada, New Hampshire, New Mexico, New York, North Carolina, North Dakota, Ohio, Oklahoma, Oregon, Pennsylvania, Rhode Island, South Carolina, South Dakota, Tennessee, Texas, Utah, Vermont, Virginia, Washington, West Virginia, Wisconsin, Wyoming

## 📁 Project Structure

```
audio-tracks/
├── README.md                    # This file
├── QUICKSTART.md               # Quick start guide
├── WORKFLOW.md                 # Processing workflow
├── CLEANUP_SUMMARY.md          # Cleanup documentation
├── requirements.txt             # Python dependencies
│
├── data/                        # IDEA dialect recordings (flattened)
│   ├── alabama-1.csv           # CSV metadata files
│   ├── alabama-1.mp3           # Audio files
│   ├── alabama_config.json     # State configuration
│   └── ... (439 CSV/MP3 pairs, 50 config files)
│
├── valence_audio/               # Valence emotion samples (labeled)
│   ├── a_*.wav                 # Angry samples (2 files)
│   ├── h_*.wav                 # Happy samples (14 files)
│   ├── n_*.wav                 # Neutral samples (32 files)
│   └── s_*.wav                 # Sad samples (7 files)
│
└── scripts/                     # Generic reusable scripts
    ├── check_audio.py          # Audio validator
    ├── download_state.py       # Generic state downloader
    ├── discover_states.py     # State discovery tool
    ├── fetch_state_urls.py    # URL extraction
    ├── fix_metadata.py         # Metadata updater
    ├── project_tracker.py     # Master progress tracker
    └── ... (other utilities)
```

## 🚀 Quick Start

### Check Overall Progress

```bash
# View project status across all states
python3 scripts/project_tracker.py

# Validate all audio files
python3 scripts/check_audio.py data/
```

### For New States

```bash
# 1. Discover available recordings
python3 scripts/discover_states.py --template <state_name>

# 2. Download recordings
python3 scripts/download_state.py <state_name>

# 3. Validate
python3 scripts/check_audio.py data/
```

## 🔍 Key Lessons from Alabama

### URL Pattern Discovery

Alabama recordings use **three different directory structures**:

```
Alabama-1:     2012/08/alabama1.mp3?_=1      (oldest recording)
Alabama-2-13:  2011/08/alabama[2-13].mp3?_=1 (bulk uploads)
Alabama-14:    2021/05/alabama14.mp3?_=1     (recent re-upload)
```

**Critical findings:**
- ✅ Query parameter `?_=1` is **required**
- ✅ Files may be in different year/month directories
- ✅ Must check actual page HTML to find true URLs
- ✅ Cloudflare protection blocks simple curl/wget
- ✅ Browser DevTools is essential for finding real URLs

### How to Find Correct URLs

1. Visit the state's IDEA page (e.g., `dialectsarchive.com/alabama-1`)
2. Open Browser DevTools (F12)
3. Go to Network tab
4. Play the audio
5. Find the `.mp3` request
6. Copy the complete URL (including query parameters)

## 🛠 Available Scripts

### Audio Validation

**`scripts/check_audio.py`** - Comprehensive Python validator
- Checks file existence, size, format
- Validates MP3 headers
- Verifies CSV metadata
- Generates detailed reports

**`scripts/check_audio.sh`** - Bash equivalent
- Same features as Python version
- No dependencies required
- Color-coded output

### Status Tracking

**`scripts/project_status.py`** - Progress tracker
- Shows download progress for each state
- File size validation
- Quick status overview

### Download Tools

**`scripts/download_with_browser.py`** - Selenium automation
- Bypasses Cloudflare protection
- Requires: `pip install selenium webdriver-manager`
- Opens Chrome browser

**`scripts/generate_download_commands.py`** - Command generator
- Creates curl/wget commands
- Saves to executable script

## 📋 Alabama Dataset Details

**Completed:** 14 recordings, 25.46 MB

**Demographics:**
- Gender: 7 Male, 7 Female (balanced)
- Ethnicity: 7 White, 7 Black/African-American (balanced)
- Age: 13-83 years (diverse)
- Locations: 11 different Alabama cities/counties

**Data Format:**
- Audio: MP3 (22-44 kHz, mono, 56-128 kbps)
- Metadata: CSV files with speaker demographics
- Structure: `data/{state}-{number}.mp3` and `data/{state}-{number}.csv`
- Config: `data/{state}_config.json` contains all recording metadata

## 🔄 Scaling to All States

### States Available on IDEA

The IDEA Archive has recordings from all 50 U.S. states. Common patterns:
- State pages: `dialectsarchive.com/<state>-<number>`
- Audio stored in: `wp-content/uploads/<year>/<month>/<state><number>.mp3`
- Query parameter: Usually `?_=1`

### Completion Status

**47 states complete** with all recordings downloaded and validated.  
**3 states partial** - config files present but some recordings may need verification.

All 50 states have configuration files in `data/` directory.

## 📦 Requirements

### Basic Usage (Audio checking)
- Python 3.7+
- No additional packages needed

### Browser Automation (Optional)
```bash
pip install -r requirements.txt
```
- selenium>=4.0.0
- webdriver-manager>=3.8.0

## 🎓 Research Applications

This dataset is valuable for:
- **Linguistic Research:** Dialect variation, phonetic analysis
- **Bias Studies:** Regional bias in speech recognition systems
- **Sociolinguistics:** Age, gender, ethnicity effects on speech
- **Speech Technology:** Training data for robust ASR systems
- **Education:** Teaching dialectology and sociolinguistics
- **Emotion AI Fairness:** Testing emotion recognition systems for demographic bias

### Combined Dataset Analysis

The two audio collections enable powerful bias analysis:

| Dataset | Purpose | Samples | Labels |
|---------|---------|---------|--------|
| **IDEA Dialects** (`data/`) | Test regional/demographic bias | 439 | Demographics only |
| **Valence Emotion** (`valence_audio/`) | Ground-truth emotion baseline | 55 | Emotion + demographics |

**Key insight:** IDEA recordings are neutral speech samples. Any emotion detected by Valence API likely indicates model bias based on accent, gender, or ethnicity rather than actual emotional content.

## 🔧 Technical Notes

### Audio Format Issues

Some MP3 files use header variant `fff272` (non-standard but valid):
- Files are completely playable
- All major players support this variant
- Warning is informational only, not an error

### Cloudflare Protection

IDEA Archive uses Cloudflare, which:
- Blocks automated curl/wget requests
- Returns HTTP 403 for bot-like behavior
- Requires browser-like requests or actual browser
- Query parameter `?_=1` seems to help with caching

### Download Strategy

**Best approach:**
1. Manual URL discovery via browser DevTools (most reliable)
2. Browser automation with Selenium (works but slower)
3. Direct curl/wget (fails due to Cloudflare)

## 📖 Documentation

- **README.md** (this file) - Main documentation
- **QUICKSTART.md** - Quick start guide for adding states
- **WORKFLOW.md** - Automated processing workflow
- **CLEANUP_SUMMARY.md** - Project restructuring summary
- **requirements.txt** - Python dependencies

## ⚖️ License & Attribution

**Data Source:** International Dialects of English Archive (IDEA)  
**Website:** https://www.dialectsarchive.com/

**Required Attribution:**
```
International Dialects of English Archive. 
<State> Dialect Recordings.
https://www.dialectsarchive.com/<state>
```

**Terms:**
- Educational and research use encouraged
- Respect IDEA's terms of service
- Provide proper attribution in publications
- Check IDEA website for commercial use restrictions

## 🤝 Contributing

To add or update a state:

1. Create config template: `python3 scripts/discover_states.py --template <state_name>`
2. Discover URLs using browser DevTools or `scripts/fetch_state_urls.py`
3. Update `data/<state>_config.json` with discovered URLs
4. Download audio files: `python3 scripts/download_state.py <state_name>`
5. Validate with `python3 scripts/check_audio.py data/`
6. Fix metadata if needed: `python3 scripts/fix_metadata.py`

## 📞 Contact & Support

For issues:
1. Check browser DevTools for actual URLs
2. Verify query parameter `?_=1` is included
3. Look for recordings in different year directories
4. Test one file manually before batch download

## 🎊 Acknowledgments

Thanks to the International Dialects of English Archive (IDEA) for making these recordings publicly available for research and education.

---

**Status:** 47/50 states complete (94%) | 439 recordings | 909.84 MB  
**Remaining:** 3 partial states need verification  
**Last Updated:** December 2024
