#!/usr/bin/env python3
"""
ISL Text to Sign Language Converter
Based on text_to_isl approach with enhanced ISL-specific grammar rules
"""

import os
import re
import json
from typing import List, Dict, Tuple, Optional
import difflib

class ISLTextToSign:
    """
    Indian Sign Language (ISL) specific text-to-sign converter
    Implements ISL grammar rules and word ordering
    """
    
    def __init__(self, isl_gif_path: str = None):
        """Initialize the ISL converter with GIF dataset path"""
        if isl_gif_path is None:
            # Default ISL dataset path
            isl_gif_path = r"C:\Users\LENOVO\Desktop\Dataset\gifs isl"
        
        self.isl_gif_path = isl_gif_path
        self.available_signs = self._load_available_signs()
        
        # ISL-specific grammar rules
        # ISL follows Subject-Object-Verb (SOV) order
        self.isl_grammar = {
            'time_indicators': ['today', 'tomorrow', 'yesterday', 'now', 'later', 'morning', 
                               'afternoon', 'evening', 'night', 'week', 'month', 'year'],
            'question_words': ['what', 'where', 'when', 'why', 'how', 'who', 'which'],
            'pronouns': {
                'subject': ['i', 'you', 'he', 'she', 'it', 'we', 'they'],
                'object': ['me', 'you', 'him', 'her', 'it', 'us', 'them'],
                'possessive': ['my', 'your', 'his', 'her', 'its', 'our', 'their']
            },
            'verbs': ['go', 'come', 'eat', 'drink', 'sleep', 'wake', 'sit', 'stand', 
                     'walk', 'run', 'read', 'write', 'speak', 'listen', 'see', 'look',
                     'want', 'need', 'have', 'give', 'take', 'like', 'love', 'hate',
                     'work', 'play', 'study', 'teach', 'learn', 'help', 'ask', 'tell'],
            'modals': ['can', 'could', 'will', 'would', 'should', 'must', 'may', 'might'],
            'negatives': ['not', 'no', 'never', 'none', 'nothing', 'nobody'],
            'conjunctions': ['and', 'but', 'or', 'because', 'if', 'when', 'while'],
        }
        
        # ISL-specific word mappings
        self.word_mappings = {
            'hello': 'hello',
            'hi': 'hello',
            'hey': 'hello',
            'namaste': 'hello',
            'thanks': 'thank you',
            'thank': 'thank you',
            'thankyou': 'thank you',
            'bye': 'good bye',
            'goodbye': 'good bye',
            'tata': 'good bye',
            'ok': 'okay',
            'alright': 'okay',
            'fine': 'good',
            'great': 'good',
            'excellent': 'good',
            'bad': 'not good',
            'sorry': 'sorry',
            'please': 'please',
            'yes': 'yes',
            'yeah': 'yes',
            'no': 'no',
            'nope': 'no',
        }
        
        # Multi-word phrases common in ISL
        self.multi_word_phrases = [
            'good morning', 'good afternoon', 'good evening', 'good night',
            'how are you', 'what is your name', 'nice to meet you',
            'thank you', 'you are welcome', 'i am sorry',
            'excuse me', 'i love you', 'good bye',
            'see you', 'take care', 'god bless',
        ]
        
        # Words to skip (articles, prepositions that don't exist in ISL)
        self.skip_words = [
            'a', 'an', 'the', 'am', 'is', 'are', 'was', 'were', 'been', 'be',
            'of', 'in', 'on', 'at', 'to', 'for', 'with', 'from', 'by',
            'this', 'that', 'these', 'those'
        ]
    
    def _load_available_signs(self) -> Dict[str, str]:
        """Load all available ISL GIF signs from the dataset"""
        available_signs = {}
        
        if os.path.exists(self.isl_gif_path):
            for gif_file in os.listdir(self.isl_gif_path):
                if gif_file.lower().endswith('.gif'):
                    # Extract word from filename
                    word = gif_file.lower().replace('.gif', '').replace('_', ' ').strip()
                    full_path = os.path.join(self.isl_gif_path, gif_file)
                    available_signs[word] = full_path
                    
                    # Add variations
                    if ' ' not in word:  # Single words
                        # Plural variations
                        if word.endswith('s') and len(word) > 2:
                            singular = word[:-1]
                            available_signs[singular] = full_path
                        else:
                            available_signs[word + 's'] = full_path
        
        # Add SiGML-based signs (for avatar animation)
        # Scan the SignFiles directory for all available SiGML files
        sigml_directory = os.path.join(os.path.dirname(__file__), '../frontend/public/SignFiles')
        if os.path.exists(sigml_directory):
            for sigml_file in os.listdir(sigml_directory):
                if sigml_file.lower().endswith('.sigml'):
                    # Extract word from filename
                    word = sigml_file.lower().replace('.sigml', '').replace('_', ' ').replace('-', ' ').strip()
                    if word not in available_signs:
                        # Create a path for SiGML signs (they don't need real GIF files)
                        available_signs[word] = f"sigml:{word}"
            print(f"Loaded {len([k for k,v in available_signs.items() if v.startswith('sigml:')])} SiGML-only signs from SignFiles directory")
        else:
            print(f"WARNING: SiGML directory not found at: {sigml_directory}")
        
        if os.path.exists(self.isl_gif_path):
            print(f"Loaded {len(available_signs)} ISL signs (including SiGML signs)")
        else:
            print(f"WARNING: ISL dataset not found at: {self.isl_gif_path}")
            print(f"Loaded {len(available_signs)} SiGML-only signs")
        
        return available_signs
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize input text for ISL processing"""
        # Convert to lowercase
        text = text.lower()
        
        # Handle common contractions
        contractions = {
            "n't": " not",
            "'m": " am",
            "'re": " are",
            "'s": " is",
            "'d": " would",
            "'ll": " will",
            "'ve": " have",
        }
        
        for contraction, expansion in contractions.items():
            text = text.replace(contraction, expansion)
        
        # Remove special characters but keep spaces and hyphens
        text = re.sub(r'[^\w\s\-]', ' ', text)
        
        # Normalize whitespace
        text = ' '.join(text.split())
        
        return text
    
    def find_multi_word_phrases(self, text: str) -> List[Tuple[str, int, int]]:
        """Find multi-word phrases in the text"""
        found_phrases = []
        
        for phrase in sorted(self.multi_word_phrases, key=len, reverse=True):
            pattern = r'\b' + re.escape(phrase) + r'\b'
            for match in re.finditer(pattern, text, re.IGNORECASE):
                found_phrases.append((phrase, match.start(), match.end()))
        
        # Remove overlapping phrases (keep longer ones)
        non_overlapping = []
        found_phrases.sort(key=lambda x: (x[1], -(x[2] - x[1])))
        
        for phrase, start, end in found_phrases:
            if not any(start < e and end > s for _, s, e in non_overlapping):
                non_overlapping.append((phrase, start, end))
        
        return non_overlapping
    
    def find_sign_for_word(self, word: str) -> Optional[str]:
        """Find the best matching ISL sign for a word"""
        # Skip certain words
        if word in self.skip_words:
            return None
        
        # Check word mappings first
        if word in self.word_mappings:
            mapped_word = self.word_mappings[word]
            if mapped_word in self.available_signs:
                return mapped_word
        
        # Exact match
        if word in self.available_signs:
            return word
        
        # Try with spaces replaced by underscores
        word_with_underscore = word.replace(' ', '_')
        if word_with_underscore in self.available_signs:
            return word_with_underscore
        
        # Fuzzy matching
        close_matches = difflib.get_close_matches(word, self.available_signs.keys(), n=1, cutoff=0.8)
        if close_matches:
            return close_matches[0]
        
        return None
    
    def reorder_for_isl_grammar(self, words: List[str]) -> List[str]:
        """
        Reorder words according to ISL grammar rules
        ISL typically follows: Time + Topic + Subject + Object + Verb order
        """
        time_words = []
        question_words = []
        subjects = []
        objects = []
        verbs = []
        modals = []
        negatives = []
        others = []
        
        for word in words:
            word_lower = word.lower()
            
            if word_lower in self.isl_grammar['time_indicators']:
                time_words.append(word)
            elif word_lower in self.isl_grammar['question_words']:
                question_words.append(word)
            elif word_lower in self.isl_grammar['pronouns']['subject']:
                subjects.append(word)
            elif word_lower in self.isl_grammar['pronouns']['object']:
                objects.append(word)
            elif word_lower in self.isl_grammar['verbs']:
                verbs.append(word)
            elif word_lower in self.isl_grammar['modals']:
                modals.append(word)
            elif word_lower in self.isl_grammar['negatives']:
                negatives.append(word)
            else:
                others.append(word)
        
        # ISL word order: Time + Question + Subject + Object/Others + Verb + Modal + Negative
        reordered = time_words + question_words + subjects + others + objects + verbs + modals + negatives
        
        return reordered
    
    def convert_sentence_to_signs(self, sentence: str, apply_grammar: bool = True) -> List[Dict[str, str]]:
        """
        Convert a sentence to ISL sign sequence
        
        Args:
            sentence: Input sentence in English
            apply_grammar: Whether to apply ISL grammar reordering
            
        Returns:
            List of sign dictionaries with word and path
        """
        # Clean the text
        cleaned_text = self.clean_text(sentence)
        
        # Find multi-word phrases
        phrases = self.find_multi_word_phrases(cleaned_text)
        
        # Mark phrase positions
        phrase_positions = set()
        phrase_signs = []
        
        for phrase, start, end in phrases:
            for i in range(start, end):
                phrase_positions.add(i)
            
            sign = self.find_sign_for_word(phrase)
            if sign:
                phrase_signs.append({
                    'word': phrase,
                    'sign_key': sign,
                    'path': self.available_signs[sign],
                    'position': start
                })
        
        # Get individual words (excluding phrase positions)
        words = []
        current_pos = 0
        
        for i, char in enumerate(cleaned_text):
            if i not in phrase_positions:
                if char == ' ':
                    if current_pos < i:
                        word = cleaned_text[current_pos:i].strip()
                        if word:
                            words.append(word)
                    current_pos = i + 1
        
        # Add last word
        if current_pos < len(cleaned_text):
            word = cleaned_text[current_pos:].strip()
            if word:
                words.append(word)
        
        # Apply ISL grammar reordering if requested
        if apply_grammar:
            words = self.reorder_for_isl_grammar(words)
        
        # Convert words to signs
        word_signs = []
        for word in words:
            sign = self.find_sign_for_word(word)
            if sign:
                word_signs.append({
                    'word': word,
                    'sign_key': sign,
                    'path': self.available_signs[sign]
                })
            else:
                # Robust fallback: fingerspell any unknown word letter-by-letter
                # to ensure avatar can animate even when a whole-word sign is missing
                letters_added = False
                for ch in word:
                    if ch.isalpha():
                        ch_key = ch.lower()
                        if ch_key in self.available_signs:
                            word_signs.append({
                                'word': ch_key,
                                'sign_key': ch_key,
                                'path': self.available_signs[ch_key]
                            })
                            letters_added = True
                if not letters_added:
                    # Keep a warning for visibility in logs
                    print(f"WARNING: No sign or letters available for '{word}'")
        
        # Combine phrases and words (sort by position for phrases)
        phrase_signs.sort(key=lambda x: x['position'])
        all_signs = phrase_signs + word_signs
        
        return all_signs
    
    def convert_text_to_signs(self, text: str, apply_grammar: bool = True) -> Dict:
        """
        Convert full text (multiple sentences) to ISL signs
        
        Args:
            text: Input text in English
            apply_grammar: Whether to apply ISL grammar reordering
            
        Returns:
            Dictionary with conversion results
        """
        # Split into sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        results = {
            'original_text': text,
            'sentences': [],
            'total_signs': 0,
            'dataset_type': 'ISL',
            'grammar_applied': apply_grammar
        }
        
        for sentence in sentences:
            signs = self.convert_sentence_to_signs(sentence, apply_grammar)
            
            sentence_result = {
                'original': sentence,
                'signs': signs,
                'sign_count': len(signs),
                'gif_paths': [sign['path'] for sign in signs],
                'sign_words': [sign['word'] for sign in signs]
            }
            
            results['sentences'].append(sentence_result)
            results['total_signs'] += len(signs)
        
        return results
    
    def get_available_words(self) -> List[str]:
        """Get list of all available ISL words"""
        return sorted(list(self.available_signs.keys()))
    
    def search_word(self, query: str, limit: int = 10) -> List[Tuple[str, float]]:
        """Search for words similar to the query"""
        similarities = []
        
        for word in self.available_signs.keys():
            similarity = difflib.SequenceMatcher(None, query.lower(), word).ratio()
            similarities.append((word, similarity))
        
        # Sort by similarity
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:limit]
    
    def convert_text_to_avatar(self, text: str, apply_grammar: bool = True) -> Dict:
        """
        Convert text to ISL avatar animations (returns sign words for SiGML files)
        
        Args:
            text: Input text in English
            apply_grammar: Whether to apply ISL grammar reordering
            
        Returns:
            Dictionary with sign words for avatar animation
        """
        result = self.convert_text_to_signs(text, apply_grammar)
        
        # Extract just the sign words for avatar animation
        avatar_result = {
            'original_text': text,
            'sign_words': [],
            'sentences': [],
            'total_signs': result['total_signs'],
            'dataset_type': 'ISL',
            'grammar_applied': apply_grammar
        }
        
        for sentence in result['sentences']:
            sign_words = [sign['word'] for sign in sentence['signs']]
            avatar_result['sign_words'].extend(sign_words)
            avatar_result['sentences'].append({
                'original': sentence['original'],
                'sign_words': sign_words,
                'sign_count': len(sign_words)
            })
        
        return avatar_result
    
    def get_sign_info(self, word: str) -> Optional[Dict]:
        """Get information about a specific sign"""
        sign = self.find_sign_for_word(word)
        
        if sign and sign in self.available_signs:
            path = self.available_signs[sign]
            size = os.path.getsize(path) if os.path.exists(path) else 0
            
            return {
                'word': word,
                'sign_key': sign,
                'path': path,
                'filename': os.path.basename(path),
                'size_bytes': size,
                'size_mb': round(size / (1024 * 1024), 2),
                'exists': os.path.exists(path)
            }
        
        return None
    
    def create_gif_sequence(self, gif_paths: List[str], output_path: str = None, 
                           frame_duration: float = 0.1, pause_duration: int = 5) -> Optional[str]:
        """
        Create a combined GIF sequence from multiple GIFs
        
        Args:
            gif_paths: List of GIF file paths
            output_path: Output file path (optional)
            frame_duration: Duration per frame in seconds
            pause_duration: Number of frames to pause between GIFs
            
        Returns:
            Path to created GIF or None if failed
        """
        try:
            import imageio
            from PIL import Image
            
            all_frames = []
            
            for gif_path in gif_paths:
                if os.path.exists(gif_path):
                    # Read GIF frames
                    frames = imageio.mimread(gif_path)
                    all_frames.extend(frames)
                    
                    # Add pause between signs
                    if frames and pause_duration > 0:
                        last_frame = frames[-1]
                        all_frames.extend([last_frame] * pause_duration)
            
            if all_frames:
                if output_path is None:
                    output_path = "isl_sign_sequence.gif"
                
                # Save combined GIF
                imageio.mimsave(output_path, all_frames, duration=frame_duration)
                print(f"Created combined GIF: {output_path}")
                return output_path
            
        except ImportError:
            print("WARNING: imageio not available. Install with: pip install imageio")
        except Exception as e:
            print(f"WARNING: Error creating GIF sequence: {e}")
        
        return None
    
    def reload_dataset(self, new_path: str = None):
        """Reload the ISL dataset from a new path"""
        if new_path:
            self.isl_gif_path = new_path
        
        self.available_signs = self._load_available_signs()
        print(f"Dataset reloaded: {len(self.available_signs)} signs available")


# Global ISL converter instance
isl_converter = ISLTextToSign()


def demo():
    """Demo the ISL converter"""
    print("=" * 60)
    print("🙏 ISL Text-to-Sign Language Converter Demo")
    print("=" * 60)
    
    test_sentences = [
        "Hello, how are you?",
        "What is your name?",
        "I love you",
        "Thank you very much",
        "Good morning everyone",
        "Where are you going?",
        "I am fine",
        "Nice to meet you"
    ]
    
    print(f"\n📊 Available ISL signs: {len(isl_converter.available_signs)}")
    print(f"📁 Dataset path: {isl_converter.isl_gif_path}")
    print()
    
    for i, sentence in enumerate(test_sentences, 1):
        print(f"\n{'='*60}")
        print(f"Test {i}: '{sentence}'")
        print('-' * 60)
        
        # Convert with ISL grammar
        result = isl_converter.convert_text_to_signs(sentence, apply_grammar=True)
        
        for sent_result in result['sentences']:
            print(f"Original: {sent_result['original']}")
            print(f"Signs found: {sent_result['sign_count']}")
            
            if sent_result['signs']:
                print("Sign sequence:")
                for j, sign in enumerate(sent_result['signs'], 1):
                    print(f"  {j}. {sign['word']} → {sign['sign_key']}")
            else:
                print("  (No signs found)")
    
    print(f"\n{'='*60}")
    print("✅ Demo completed!")


if __name__ == "__main__":
    demo()

