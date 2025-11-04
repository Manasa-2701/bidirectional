#!/usr/bin/env python3
"""
Demo script for the new ISL Text-to-Sign converter
Tests the enhanced ISL-specific conversion functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from isl_text_to_sign import isl_converter

def demo_basic_conversion():
    """Demo basic text-to-ISL conversion"""
    print("=" * 70)
    print("🙏 ISL Text-to-Sign Converter - Basic Conversion Demo")
    print("=" * 70)
    
    test_sentences = [
        "Hello, how are you?",
        "What is your name?",
        "I love you",
        "Thank you very much",
        "Good morning everyone",
        "Where are you going?",
        "I am fine",
        "Nice to meet you",
        "I want to eat food",
        "Can you help me?"
    ]
    
    print(f"\n📊 Available ISL signs: {len(isl_converter.available_signs)}")
    print(f"📁 Dataset path: {isl_converter.isl_gif_path}\n")
    
    for i, sentence in enumerate(test_sentences, 1):
        print(f"\n{'='*70}")
        print(f"📝 Test {i}: '{sentence}'")
        print('-' * 70)
        
        # Convert with ISL grammar
        result = isl_converter.convert_text_to_signs(sentence, apply_grammar=True)
        
        for sent_result in result['sentences']:
            if sent_result['signs']:
                print(f"✅ Signs found: {sent_result['sign_count']}")
                print("Sign sequence (ISL order):")
                for j, sign in enumerate(sent_result['signs'], 1):
                    print(f"  {j}. '{sign['word']}' → {sign['sign_key']}")
            else:
                print("❌ No signs found")

def demo_grammar_comparison():
    """Demo ISL grammar reordering vs original order"""
    print("\n" + "=" * 70)
    print("📚 ISL Grammar Reordering Demo")
    print("=" * 70)
    
    test_sentences = [
        "I want to eat food",
        "You are going to school",
        "He will come tomorrow",
        "What is your name?"
    ]
    
    for sentence in test_sentences:
        print(f"\n{'='*70}")
        print(f"Original: '{sentence}'")
        print('-' * 70)
        
        # Without grammar reordering
        result_no_grammar = isl_converter.convert_text_to_signs(sentence, apply_grammar=False)
        print("📝 Without ISL grammar:")
        for sent in result_no_grammar['sentences']:
            words = [sign['word'] for sign in sent['signs']]
            print(f"  {' → '.join(words)}")
        
        # With grammar reordering
        result_with_grammar = isl_converter.convert_text_to_signs(sentence, apply_grammar=True)
        print("🙏 With ISL grammar (SOV order):")
        for sent in result_with_grammar['sentences']:
            words = [sign['word'] for sign in sent['signs']]
            print(f"  {' → '.join(words)}")

def demo_word_search():
    """Demo word search functionality"""
    print("\n" + "=" * 70)
    print("🔍 ISL Word Search Demo")
    print("=" * 70)
    
    search_queries = ["hello", "food", "happy", "school", "family"]
    
    for query in search_queries:
        print(f"\n🔎 Searching for: '{query}'")
        results = isl_converter.search_word(query, limit=5)
        
        if results:
            print("Similar words found:")
            for word, similarity in results:
                percentage = similarity * 100
                bar = "█" * int(percentage / 10)
                print(f"  {word:20s} [{bar:10s}] {percentage:.1f}%")
        else:
            print("  No similar words found")

def demo_multi_sentence():
    """Demo multi-sentence conversion"""
    print("\n" + "=" * 70)
    print("📄 Multi-Sentence Conversion Demo")
    print("=" * 70)
    
    text = "Hello! How are you? I am fine. Thank you very much. Good bye!"
    
    print(f"\nOriginal text:")
    print(f"  {text}")
    print()
    
    result = isl_converter.convert_text_to_signs(text, apply_grammar=True)
    
    print(f"Total signs generated: {result['total_signs']}")
    print(f"Sentences processed: {len(result['sentences'])}")
    print()
    
    for i, sent in enumerate(result['sentences'], 1):
        print(f"\nSentence {i}: '{sent['original']}'")
        print(f"Signs: {sent['sign_count']}")
        if sent['signs']:
            words = [sign['word'] for sign in sent['signs']]
            print(f"Sequence: {' → '.join(words)}")

def demo_sign_info():
    """Demo getting information about specific signs"""
    print("\n" + "=" * 70)
    print("ℹ️ Sign Information Demo")
    print("=" * 70)
    
    words = ["hello", "thank you", "good morning", "food", "water"]
    
    for word in words:
        info = isl_converter.get_sign_info(word)
        print(f"\n📌 Word: '{word}'")
        if info:
            print(f"  Sign key: {info['sign_key']}")
            print(f"  Filename: {info['filename']}")
            print(f"  Size: {info['size_mb']} MB")
            print(f"  Path exists: {'✅' if info['exists'] else '❌'}")
        else:
            print("  ❌ Sign not found in dataset")

def demo_gif_sequence():
    """Demo creating combined GIF sequences"""
    print("\n" + "=" * 70)
    print("🎬 GIF Sequence Creation Demo")
    print("=" * 70)
    
    sentence = "Hello, how are you?"
    
    print(f"\nConverting: '{sentence}'")
    result = isl_converter.convert_text_to_signs(sentence, apply_grammar=True)
    
    for sent in result['sentences']:
        if sent['gif_paths']:
            print(f"\nFound {len(sent['gif_paths'])} GIFs")
            
            # Create combined GIF
            output_path = "demo_isl_sequence.gif"
            combined_gif = isl_converter.create_gif_sequence(
                sent['gif_paths'], 
                output_path=output_path,
                frame_duration=0.15,
                pause_duration=3
            )
            
            if combined_gif:
                print(f"✅ Combined GIF created: {combined_gif}")
            else:
                print("⚠️ Could not create combined GIF (missing imageio library)")

def demo_statistics():
    """Show statistics about the ISL dataset"""
    print("\n" + "=" * 70)
    print("📊 ISL Dataset Statistics")
    print("=" * 70)
    
    all_words = isl_converter.get_available_words()
    
    print(f"\nTotal signs available: {len(all_words)}")
    print(f"Dataset path: {isl_converter.isl_gif_path}")
    
    # Categorize words
    categories = {
        'Greetings': ['hello', 'good morning', 'good afternoon', 'good evening', 
                     'good night', 'goodbye', 'good bye', 'thank you'],
        'Question Words': ['what', 'where', 'when', 'why', 'how', 'who', 'which'],
        'Pronouns': ['i', 'you', 'he', 'she', 'we', 'they', 'my', 'your', 'his', 'her'],
        'Common Verbs': ['go', 'come', 'eat', 'drink', 'sleep', 'read', 'write', 'see', 'want'],
        'Family': ['mother', 'father', 'brother', 'sister', 'son', 'daughter', 'family'],
        'Food': ['food', 'water', 'rice', 'bread', 'tea', 'coffee', 'milk'],
        'Colors': ['red', 'blue', 'green', 'yellow', 'black', 'white', 'color'],
        'Numbers': ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
    }
    
    print("\n📚 Available words by category:")
    for category, words in categories.items():
        found = [w for w in words if w in all_words]
        print(f"\n  {category} ({len(found)}/{len(words)}):")
        if found:
            print(f"    ✅ {', '.join(found[:10])}")
            if len(found) > 10:
                print(f"    ... and {len(found) - 10} more")
        else:
            print(f"    ❌ None found")

def main():
    """Run all demos"""
    print("\n" + "=" * 70)
    print("🚀 Starting ISL Text-to-Sign Converter Demos")
    print("=" * 70)
    
    try:
        # Run all demos
        demo_basic_conversion()
        demo_grammar_comparison()
        demo_word_search()
        demo_multi_sentence()
        demo_sign_info()
        demo_statistics()
        
        # Optional: Create GIF sequence (requires imageio)
        try:
            demo_gif_sequence()
        except Exception as e:
            print(f"\n⚠️ GIF sequence demo skipped: {e}")
        
        print("\n" + "=" * 70)
        print("🎉 All demos completed successfully!")
        print("=" * 70)
        
        print("\n💡 Integration tips:")
        print("  - Use apply_grammar=True for proper ISL word order")
        print("  - The converter automatically handles multi-word phrases")
        print("  - Check sign_info() for details about available signs")
        print("  - Use search_word() to find similar signs")
        
        print("\n📚 To use in your application:")
        print("  from isl_text_to_sign import isl_converter")
        print("  result = isl_converter.convert_text_to_signs('Your text here')")
        
    except Exception as e:
        print(f"\n❌ Error running demos: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()









