#!/usr/bin/env python3
"""
Demo script for the Enhanced Sign Language Translator
Tests the sentence-to-GIF conversion functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sentence_to_gif_converter import gif_converter
from enhanced_sign_language_model import enhanced_sign_model

def demo_text_to_gif():
    """Demo the text-to-GIF conversion functionality"""
    print("🤟 Enhanced Sign Language Translator Demo")
    print("=" * 50)
    
    # Test sentences
    test_sentences = [
        "Hello, how are you?",
        "Thank you very much",
        "Good morning everyone",
        "I love you",
        "What is your name?",
        "The weather is beautiful today",
        "Please help me",
        "Good night, sleep well"
    ]
    
    print(f"📊 Available GIFs: {len(gif_converter.get_available_words())}")
    print(f"🧠 ML Model loaded: {enhanced_sign_model.landmark_model is not None}")
    print()
    
    for i, sentence in enumerate(test_sentences, 1):
        print(f"📝 Test {i}: '{sentence}'")
        print("-" * 40)
        
        try:
            # Convert sentence to GIFs
            result = gif_converter.convert_text_to_gifs(sentence)
            
            if result['total_gifs'] > 0:
                print(f"✅ Successfully converted to {result['total_gifs']} GIFs")
                
                for j, sentence_result in enumerate(result['sentences']):
                    print(f"  Sentence {j+1}: '{sentence_result['original']}'")
                    print(f"  GIFs found: {sentence_result['gif_count']}")
                    
                    # Show the GIF paths
                    for k, gif_path in enumerate(sentence_result['gif_paths']):
                        gif_info = gif_converter.get_gif_info(gif_path)
                        if gif_info:
                            print(f"    {k+1}. {gif_info['word']} ({gif_info['size_mb']}MB)")
                
                # Try to create a combined GIF sequence
                all_gif_paths = []
                for sentence_result in result['sentences']:
                    all_gif_paths.extend(sentence_result['gif_paths'])
                
                output_path = f"demo_output_{i}.gif"
                combined_gif = gif_converter.create_gif_sequence(all_gif_paths, output_path)
                
                if combined_gif:
                    print(f"🎬 Combined GIF created: {combined_gif}")
                else:
                    print("⚠️ Could not create combined GIF (missing dependencies)")
                    
            else:
                print("❌ No GIFs found for this sentence")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print()

def demo_word_search():
    """Demo the word search functionality"""
    print("🔍 Word Search Demo")
    print("=" * 30)
    
    test_words = ["hello", "computer", "happy", "school", "family"]
    
    for word in test_words:
        print(f"Searching for: '{word}'")
        similar_words = gif_converter.search_similar_words(word, limit=5)
        
        if similar_words:
            print("  Similar words found:")
            for similar_word, similarity in similar_words:
                print(f"    - {similar_word} (similarity: {similarity:.2f})")
        else:
            print("  No similar words found")
        print()

def demo_available_words():
    """Show available words in the dataset"""
    print("📚 Available Words in Dataset")
    print("=" * 35)
    
    words = gif_converter.get_available_words()
    
    # Show categories
    categories = {
        'Greetings': ['hello', 'good morning', 'good evening', 'good night', 'thank you'],
        'Family': ['mother', 'father', 'sister', 'brother', 'family'],
        'Colors': ['red', 'blue', 'green', 'yellow', 'black', 'white'],
        'Numbers': ['one', 'two', 'three', 'four', 'five'],
        'Common Objects': ['book', 'pen', 'phone', 'car', 'house']
    }
    
    for category, category_words in categories.items():
        print(f"\n{category}:")
        found_words = [word for word in category_words if word in words]
        if found_words:
            for word in found_words:
                print(f"  ✅ {word}")
        else:
            print("  ❌ No words found in this category")
    
    print(f"\n📊 Total available words: {len(words)}")

def demo_ml_model():
    """Demo the ML model functionality"""
    print("🧠 Machine Learning Model Demo")
    print("=" * 35)
    
    # Load the model
    print("Loading enhanced ML model...")
    enhanced_sign_model.load_models()
    
    print(f"✅ Landmark model loaded: {enhanced_sign_model.landmark_model is not None}")
    print(f"✅ Video model loaded: {enhanced_sign_model.video_model is not None}")
    print(f"📋 Available labels: {len(enhanced_sign_model.labels)}")
    
    # Show some labels
    print("Sample labels:", enhanced_sign_model.labels[:10])
    print()

def main():
    """Run all demos"""
    print("🚀 Starting Enhanced Sign Language Translator Demos")
    print("=" * 60)
    print()
    
    # Demo 1: Text to GIF conversion
    demo_text_to_gif()
    
    # Demo 2: Word search
    demo_word_search()
    
    # Demo 3: Available words
    demo_available_words()
    
    # Demo 4: ML model
    demo_ml_model()
    
    print("🎉 All demos completed!")
    print("\n💡 To run the full application:")
    print("   python enhanced_app.py")
    print("   Then visit: http://localhost:5000")

if __name__ == "__main__":
    main() 