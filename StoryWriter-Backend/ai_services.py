def generate_writer_block_suggestions(text):
    return {
        "plot_twists": [
            "A hidden secret is revealed.",
            "A trusted friend betrays the protagonist.",
            "The setting was an illusion."
        ],
        "conflict": "The character must choose between truth and loyalty."
    }


def calculate_creativity(text):
    words = text.split()
    total_words = len(words)
    
    if total_words == 0:
        return {"score": 0, "feedback": ["Start writing your story first."]}

    unique_words = len(set(words))

    score = 0

    if total_words > 100:
        score += 30
    if unique_words / total_words > 0.5:
        score += 30
    if text.count('"') >= 2:
        score += 20

    feedback = []

    if total_words < 100:
        feedback.append("Try writing a bit more to develop your story.")
    if text.count('"') < 2:
        feedback.append("Consider adding dialogue to make it engaging.")

    return {
        "score": score,
        "feedback": feedback
    }