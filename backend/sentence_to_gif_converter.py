import os
import nltk
import re
import difflib
from nltk.corpus import stopwords, wordnet as wn
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk import pos_tag
from nltk.stem import WordNetLemmatizer
import string
import json
from typing import List, Dict, Tuple, Optional

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('averaged_perceptron_tagger', quiet=True)
    nltk.download('wordnet', quiet=True)
    nltk.download('omw-1.4', quiet=True)
except:
    pass

class SentenceToGifConverter:
    def __init__(self, gif_path: str = None, preserve_order: bool = True):
        """Initialize the converter with GIF dataset path"""
        if gif_path is None:
            # Try ASL dataset first, fallback to ISL, then BSL
            asl_path = r"C:\Users\LENOVO\Desktop\Dataset\asl"
            isl_path = r"C:\Users\LENOVO\Desktop\Dataset\gifs isl"
            bsl_path = r"C:\Users\LENOVO\Desktop\Dataset\bsl"
            
            if os.path.exists(asl_path):
                self.gif_path = asl_path
                self.dataset_type = "ASL"
                print("Using ASL dataset")
            elif os.path.exists(isl_path):
                self.gif_path = isl_path
                self.dataset_type = "ISL"
                print("Using ISL dataset")
            elif os.path.exists(bsl_path):
                self.gif_path = bsl_path
                self.dataset_type = "BSL"
                print("Using BSL dataset")
            else:
                # Fallback to ISL if none exist
                self.gif_path = isl_path
                self.dataset_type = "ISL"
                print("No dataset found, using ISL as fallback")
        else:
            self.gif_path = gif_path
            self.dataset_type = "CUSTOM"
            
        # Control whether to preserve original word order or use ISL grammar
        self.preserve_order = preserve_order
            
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words("english")) - {
            "he", "she", "i", "you", "it", "we", "they", "am", "is", "are", "was", "were"
        }
        
        # Load available GIFs
        self.available_gifs = self._load_available_gifs()
        
        # Enhanced multi-word phrases with common sign language expressions
        self.multi_word_phrases = [
            "good morning", "good evening", "good night", "good afternoon",
            "how are you", "thank you", "you're welcome", "nice to meet you",
            "see you later", "take care", "good bye", "good luck",
            "cell phone", "train station", "train ticket", "t-shirt"
        ]
        
        # Word-to-GIF mapping for common words
        self.word_mapping = {
            "hello": "hello",
            "hi": "hello", 
            "thanks": "thank you",
            "thank": "thank you",
            "bye": "good bye",
            "goodbye": "good bye"
        }
        
        # ISL grammar rules (Subject-Object-Verb order)
        self.isl_grammar = {
            'subject_pronouns': ['i', 'you', 'he', 'she', 'it', 'we', 'they'],
            'object_pronouns': ['me', 'him', 'her', 'us', 'them'],
            'time_words': ['today', 'tomorrow', 'yesterday', 'now', 'later'],
            'question_words': ['what', 'where', 'when', 'why', 'how', 'who']
        }
    
    def _load_available_gifs(self) -> Dict[str, str]:
        """Load all available GIFs from the dataset"""
        available_gifs = {}
        
        if os.path.exists(self.gif_path):
            for gif_file in os.listdir(self.gif_path):
                if gif_file.endswith('.gif'):
                    # Remove .gif extension and convert to lowercase
                    word = gif_file.lower().replace('.gif', '')
                    full_path = os.path.join(self.gif_path, gif_file)
                    available_gifs[word] = full_path
                    
                    # Also add singular/plural variations
                    if word.endswith('s'):
                        singular = word[:-1]
                        available_gifs[singular] = full_path
                    else:
                        plural = word + 's'
                        available_gifs[plural] = full_path
        
        print(f"Loaded {len(available_gifs)} {self.dataset_type} GIF mappings")
        return available_gifs
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize input text"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove punctuation except for contractions
        text = re.sub(r'[^\w\s\']', ' ', text)
        
        # Handle contractions
        text = re.sub(r"n't", " not", text)
        text = re.sub(r"'re", " are", text)
        text = re.sub(r"'s", " is", text)
        text = re.sub(r"'d", " would", text)
        text = re.sub(r"'ll", " will", text)
        text = re.sub(r"'ve", " have", text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def get_synonyms(self, word: str) -> set:
        """Get synonyms for a word using WordNet"""
        synonyms = set()
        try:
            for syn in wn.synsets(word):
                for lemma in syn.lemmas():
                    synonym = lemma.name().lower().replace('_', ' ')
                    synonyms.add(synonym)
        except:
            pass
        return synonyms
    
    def get_hypernyms(self, word: str) -> set:
        """Get hypernyms (generalized categories) for a word"""
        hypernyms = set()
        try:
            synsets = wn.synsets(word, pos=wn.NOUN)
            for synset in synsets:
                for hypernym in synset.hypernyms():
                    for lemma in hypernym.lemmas():
                        hypernyms.add(lemma.name().lower().replace('_', ' '))
        except:
            pass
        return hypernyms
    
    def find_best_match(self, word: str, threshold: float = 0.7) -> Optional[str]:
        """Find the best matching GIF for a word"""
        # Check word mapping first
        if word in self.word_mapping:
            mapped_word = self.word_mapping[word]
            if mapped_word in self.available_gifs:
                return mapped_word
        
        # Exact match
        if word in self.available_gifs:
            return word
        
        # Lemmatized match
        lemma = self.lemmatizer.lemmatize(word)
        if lemma in self.available_gifs:
            return lemma
        
        # Synonym match
        synonyms = self.get_synonyms(word)
        for synonym in synonyms:
            if synonym in self.available_gifs:
                return synonym
        
        # Hypernym match
        hypernyms = self.get_hypernyms(word)
        for hypernym in hypernyms:
            if hypernym in self.available_gifs:
                return hypernym
        
        # Fuzzy matching
        close_matches = difflib.get_close_matches(word, self.available_gifs.keys(), n=1, cutoff=threshold)
        if close_matches:
            return close_matches[0]
        
        return None
    
    def reorder_for_isl(self, tokens: List[Tuple[str, str]]) -> List[str]:
        """Reorder tokens to follow ISL grammar (Subject-Object-Verb)"""
        subjects = []
        objects = []
        verbs = []
        others = []
        
        for word, tag in tokens:
            if tag in ['NN', 'NNS', 'NNP', 'NNPS']:  # Nouns
                objects.append(word)
            elif tag in ['VB', 'VBD', 'VBG', 'VBN', 'VBP', 'VBZ']:  # Verbs
                verbs.append(word)
            elif word in self.isl_grammar['subject_pronouns']:
                subjects.append(word)
            else:
                others.append(word)
        
        # ISL order: Object + Subject + Verb + Others
        reordered = objects + subjects + verbs + others
        return reordered
    
    def convert_sentence_to_gifs(self, sentence: str) -> List[str]:
        """Convert a sentence to a sequence of GIF paths"""
        # Clean the input text
        cleaned_text = self.clean_text(sentence)
        
        # Handle multi-word phrases first
        gif_paths = []
        remaining_text = cleaned_text
        
        # First, find all multi-word phrases and their positions
        phrase_positions = []
        for phrase in sorted(self.multi_word_phrases, key=len, reverse=True):
            if phrase in remaining_text:
                start_pos = remaining_text.find(phrase)
                phrase_positions.append((phrase, start_pos))
        
        # Sort phrases by their position in the original text
        phrase_positions.sort(key=lambda x: x[1])
        
        # Add phrases in original order
        for phrase, _ in phrase_positions:
            match = self.find_best_match(phrase)
            if match:
                gif_paths.append(self.available_gifs[match])
                remaining_text = remaining_text.replace(phrase, '')
        
        # Tokenize remaining text
        tokens = word_tokenize(remaining_text)
        
        # Remove stopwords but keep important words
        filtered_tokens = []
        for word in tokens:
            if word not in self.stop_words or word in self.isl_grammar['subject_pronouns']:
                filtered_tokens.append(word)
        
        # POS tagging
        tagged_tokens = pos_tag(filtered_tokens)
        
        # For remaining words, use original order if preserve_order is True
        if self.preserve_order:
            # Convert words to GIFs in original order
            for word in filtered_tokens:
                match = self.find_best_match(word)
                if match:
                    gif_paths.append(self.available_gifs[match])
                else:
                    print(f"⚠️ No GIF found for: {word}")
        else:
            # Use ISL grammar reordering
            reordered_tokens = self.reorder_for_isl(tagged_tokens)
            for word in reordered_tokens:
                match = self.find_best_match(word)
                if match:
                    gif_paths.append(self.available_gifs[match])
                else:
                    print(f"⚠️ No GIF found for: {word}")
        
        return gif_paths
    
    def convert_text_to_gifs(self, text: str) -> Dict[str, List[str]]:
        """Convert a full text (multiple sentences) to GIF sequences"""
        # Split into sentences
        sentences = sent_tokenize(text)
        
        result = {
            'sentences': [],
            'total_gifs': 0
        }
        
        for sentence in sentences:
            gif_paths = self.convert_sentence_to_gifs(sentence)
            result['sentences'].append({
                'original': sentence,
                'gif_paths': gif_paths,
                'gif_count': len(gif_paths)
            })
            result['total_gifs'] += len(gif_paths)
        
        return result
    
    def get_gif_info(self, gif_path: str) -> Dict[str, str]:
        """Get information about a GIF file"""
        if os.path.exists(gif_path):
            filename = os.path.basename(gif_path)
            word = filename.lower().replace('.gif', '')
            size = os.path.getsize(gif_path)
            return {
                'filename': filename,
                'word': word,
                'path': gif_path,
                'size_bytes': size,
                'size_mb': round(size / (1024 * 1024), 2)
            }
        return None
    
    def create_gif_sequence(self, gif_paths: List[str], output_path: str = None) -> str:
        """Create a combined GIF sequence from multiple GIFs"""
        try:
            import imageio
            from PIL import Image
            
            frames = []
            
            for gif_path in gif_paths:
                if os.path.exists(gif_path):
                    # Read GIF and extract frames
                    gif = imageio.mimread(gif_path)
                    frames.extend(gif)
                    
                    # Add a small pause between GIFs
                    if len(frames) > 0:
                        # Add 5 frames of the last frame as pause
                        last_frame = frames[-1]
                        for _ in range(5):
                            frames.append(last_frame)
            
            if frames:
                if output_path is None:
                    output_path = "combined_sign_sequence.gif"
                
                imageio.mimsave(output_path, frames, duration=0.1)
                return output_path
            
        except ImportError:
            print("⚠️ imageio or PIL not available. Cannot create combined GIF.")
        except Exception as e:
            print(f"⚠️ Error creating GIF sequence: {e}")
        
        return None
    
    def get_available_words(self) -> List[str]:
        """Get list of all available words in the dataset"""
        return list(self.available_gifs.keys())
    
    def switch_dataset(self, dataset_type: str):
        """Switch between ASL, ISL, and BSL datasets"""
        if dataset_type == "ASL":
            asl_path = r"C:\Users\LENOVO\Desktop\Dataset\asl"
            if os.path.exists(asl_path):
                self.gif_path = asl_path
                self.dataset_type = "ASL"
                self.available_gifs = self._load_available_gifs()
                return True
        elif dataset_type == "ISL":
            isl_path = r"C:\Users\LENOVO\Desktop\Dataset\gifs isl"
            if os.path.exists(isl_path):
                self.gif_path = isl_path
                self.dataset_type = "ISL"
                self.available_gifs = self._load_available_gifs()
                return True
        elif dataset_type == "BSL":
            bsl_path = r"C:\Users\LENOVO\Desktop\Dataset\bsl"
            if os.path.exists(bsl_path):
                self.gif_path = bsl_path
                self.dataset_type = "BSL"
                self.available_gifs = self._load_available_gifs()
                return True
        return False
    
    
    def search_similar_words(self, word: str, limit: int = 5) -> List[Tuple[str, float]]:
        """Search for words similar to the input word"""
        similarities = []
        
        for available_word in self.available_gifs.keys():
            similarity = difflib.SequenceMatcher(None, word.lower(), available_word).ratio()
            similarities.append((available_word, similarity))
        
        # Sort by similarity and return top matches
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:limit]

# Global converter instance
gif_converter = SentenceToGifConverter() 