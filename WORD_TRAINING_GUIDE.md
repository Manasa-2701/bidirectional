# 📚 Word-Based Sign Language Training Guide

The system has been updated to detect **words** (like "HELLO", "THANK_YOU") instead of individual letters.

## 🎯 Available Words

The model can currently detect these words:
- **HELLO** - Greeting gesture
- **THANK_YOU** - Thank you gesture  
- **YES** - Yes gesture
- **NO** - No gesture
- **PLEASE** - Please gesture
- **SORRY** - Sorry gesture
- **GOOD_MORNING** - Good morning gesture
- **GOOD_NIGHT** - Good night gesture
- **HOW_ARE_YOU** - How are you gesture
- **I_LOVE_YOU** - I love you gesture
- **WELCOME** - Welcome gesture
- **GOODBYE** - Goodbye gesture
- **EAT** - Eating gesture
- **DRINK** - Drinking gesture
- **WATER** - Water gesture
- **FOOD** - Food gesture
- **SLEEP** - Sleep gesture
- **WAKE_UP** - Wake up gesture
- **NOTHING** - No sign/rest position

## 🚀 How to Train the Model

### Step 1: Collect Training Data

Run the training script:

```bash
cd backend
python train_words.py
```

### Step 2: Follow the Interactive Menu

1. **Choose option 1**: "Collect training data for a word"
2. **Enter the word** you want to train (e.g., "HELLO")
3. **Show the sign** in front of your camera
4. **Press SPACE** to capture samples (aim for 10-20 samples per word)
5. **Press 'q'** when done

### Step 3: Train the Model

1. **Choose option 2**: "Train the model with collected data"
2. The model will train on all collected samples
3. The trained model will be saved automatically

### Tips for Better Training:

- ✅ **Collect 10-20 samples per word** for better accuracy
- ✅ **Vary your hand position slightly** (left, right, center)
- ✅ **Hold each sign steady** when pressing SPACE
- ✅ **Train multiple words** before training the model
- ✅ **Use good lighting** for better detection

## 📊 Check Training Data

Choose **option 3** to see:
- Total number of samples collected
- Number of samples per word
- Which words have been trained

## 🎬 Using the Trained Model

After training, restart your Flask backend:

```bash
cd backend
python app.py
```

The model will automatically load and use the trained data for word detection.

## 🔧 Adding New Words

To add a new word:

1. Run `train_words.py`
2. Choose option 1
3. Enter a new word name (e.g., "SORRY")
4. Collect samples for that word
5. Train the model

The new word will be automatically added to the model's vocabulary.

## 📝 Example Training Session

```
=== Collecting samples for word: HELLO ===
Press SPACE to capture a sample (hold the sign steady)
Press 'q' when done collecting samples
Aim for 10-20 samples per word

Sample 1 captured!
Sample 2 captured!
...
Sample 15 captured!

✅ Collected 15 samples for 'HELLO'
Total samples: 15
```

## 🎯 Next Steps

1. **Train common words first**: HELLO, YES, NO, THANK_YOU
2. **Test detection** after training each word
3. **Collect more samples** if detection accuracy is low
4. **Expand vocabulary** gradually with more words

Happy training! 🎉

