# CSE-519 Final Project Report

## Final Report

### Abstract

The game of 20 Questions involves a subject (person) having an object,
profession, or concept in their mind while players (guessers) ask questions to
narrow down and guess the answer, with a limit of 20 questions. Our project
aims to evaluate the performance of large language models (LLMs) in both roles:
the subject and the player.

Throughout the years, LLMs have gotten better at emulating human conversations
and playing games at levels comparable to (or even exceeding) professionals.
We aim to see how well they have really gotten and which LLMs perform best at
these tasks. Not only will we investigate their performance in the game, but
we will also judge how human-like they sound when posing questions. We will
also look into reasons why certain LLMs are better than others by investigating
how they were trained and the purposes for which they were built.

### Background and Previous Work

According to C. R. S. Kumar in the paper *Large Language Models (LLM) for
Automating 20 Questions Game*, the game used to be accomplished by “using
decision trees, heuristic algorithms, or rule-based systems that map out
potential objects and the corresponding questions that might lead to their
identification. However, these methods often struggle with the complexity and
variability inherent in human language, especially when dealing with ambiguous
or less common objects.” Kumar uses one LLM as a guesser and another LLM as the
answerer. The paper uses data gathered from a Kaggle competition, along with
other sources.

In 2024, Kaggle hosted a competition to see who could create the best LLM for
the 20 Questions game. Each team could submit bots to play games against other
bots. The winning approach used two LLMs to handle different types of
questions: Meta Llama 3 8B Instruct as the general-purpose LLM and DeepSeek
Math to handle complex mathematical questions about the keyword. The
competition featured a cooperative 2-versus-2 game, with each team consisting
of a questioner and answerer. Our work simplifies this to a conventional
one-versus-one implementation.

While previous work has demonstrated that LLMs can participate in 20 Questions,
there is still an opportunity to investigate how different language models
compare when assigned different roles.

The questioner and answerer require different capabilities. The questioner
must demonstrate strategic reasoning, effective question selection, and the
ability to interpret previous responses. The answerer must demonstrate factual
knowledge, consistency, and the ability to interpret questions accurately.
Because of this, a model that performs well as a questioner may not perform
well as an answerer. Since our project requires each model to perform both
roles, the models chosen need to be well balanced. The winning model may not
be the best guesser or the best answerer.

### Approach

Our approach involved finding LLMs and researching what they were originally
created for. We played 20 Questions directly with each LLM as a
player/questioner and evaluated performance based on how many questions it
took to guess the object and whether it guessed correctly.

We used several metrics, including a metric called question humanness. A
question receives credit if it starts with a word such as *is*, *do*, or
*have*; has not been repeated in the same game; includes a question mark at
the end; and is between 5 and 20 words long. Each question is scored on this
metric, with a score between 0 and 1. We also counted the bytes loaded by each
model to gauge RAM and VRAM usage. This metric was separated by questioner and
answerer. We had to give up on having the answerer generate the subject and
instead used a set list of subjects.

### Models and Data

For many of the models we considered, we were searching for four main
characteristics:

- **Knowledge:** How good it is with facts and scientific know-how.
- **Humanness:** How naturally it poses questions, as opposed to sounding like
  a bot.
- **Size:** We want to investigate how well small models perform compared to
  larger models. Does Occam’s razor hold? Do simpler, lightweight models do
  the job just as well?
- **Logic and reasoning:** How well it performs at logic and deduction, which
  are key to narrowing down the questions and reaching the answer faster.

#### Candidate Models

- **Xwin-LM:** Xwin-LM is based on Llama 2 and is optimized for emulating
  human-like conversations. It performed well on several benchmarks, even
  exceeding GPT-4 in the AlpacaEval benchmark, which evaluated models for
  instruction following. We think its ability to better emulate human
  conversations will help it come up with questions.
- **Command-R:** Command-R is an LLM optimized for conversations with long
  contexts. It was developed by Cohere Labs to have grounded generation
  capabilities, meaning it is optimized for generating responses based on
  supplied texts or documents. We believe it might be a good guesser because
  it does well with long contexts and, by extension, could perform well even
  with several small questions.
- **Cipher:** Cipher is a model optimized for human-like conversations where
  the context or topic remains the same. It is good at giving direct, precise
  answers and uses low memory. Its outputs are well structured. Since the
  topic remains the same in 20 Questions, Cipher might perform well because it
  may be less likely to stray from the topic while asking questions.
- **Spark-X2.5-4B:** A general-purpose language model specialized in writing,
  reasoning, and conversations. One advantage is that it has lower overhead
  compared with models that have a larger context. We think its specialization
  in reasoning will help it perform well in 20 Questions.
- **Thoxhuman-chat-8b:** Thox is a digital-human conversation model that can
  adapt its persona based on what is specified. It is good at emulating natural
  dialogue and does a decent job answering with verified facts. It is based on
  the Qwen3 model. Since Thox is good with facts, it might be able to guess
  quickly, before reaching question 20. Its natural-dialogue emulation may
  also help it pose questions when playing as the questioner/player.
- **Apollo-Astralis-4B:** Apollo-Astralis is built for deep logical thinking
  and customized for Human-AI collaboration. It has strong conversational
  reasoning and communicates in a way that emulates human empathy. It can work
  with as little as 4 GB RAM and occupy about 2.5 GB of disk space. We think
  its specialization in logical thinking might make it good for 20 Questions.
  It would also be interesting to see whether lightweight models can achieve
  this.
- **Billy:** Billy stands for “Better Interaction Language Learning Yield” and
  is customized for conversation tasks and sounding less like a bot and more
  like a real human in casual conversation. It occupies 4.1 GB of space and is
  relatively lightweight. We think its customization for conversational
  tasks will make it better at posing questions more naturally.

We may also use historical question sets available for 20 Questions games and
see how well each model performs with those legacy questions. This would give
us a good benchmark for comparison.

There was a *Twenty Questions* show that aired in 1949 on WOR-TV and NBC.
Although not all episodes are available because some records were lost, we
think it would be possible to use questions and topics from the show to create
our own benchmark.

- [Twenty Questions (TV series, 1949– )](https://www.imdb.com/title/tt0320997/)
- [CLiPS 20Q dataset on Hugging Face](https://huggingface.co/datasets/clips/20Q/viewer/default/train)

### Evaluation Plan

Our evaluation focuses on four dimensions: overall game performance, word
selection, question quality, and answer accuracy.

- **Game performance:** Measure win rate and the average number of questions
  needed to identify the hidden word. Test all pairings of at least four LLMs,
  with each model serving as both questioner and answerer, to identify
  differences between roles and self-play.
- **Word selection:** Compare the distribution and diversity of
  model-selected words across categories (nouns, places, people, and general
  vocabulary) against a uniform random baseline.
- **Question quality:** Measure how effectively questions reduce the
  remaining candidate space, using information gain to assess how closely
  questions divide possibilities in half.
- **Answer accuracy:** Compare responses against known facts about the hidden
  word, measuring truthfulness and consistency while identifying misleading
  or contradictory answers.
- **Question humanness:** Identify characteristics that make
  sentences/questions sound more human and use them to develop an evaluation
  metric.
- **Computational efficiency:** If time and resources permit, evaluate peak
  RAM and VRAM usage, response time, and token consumption. This will allow
  us to examine the trade-off between game performance and resource
  requirements, identifying models that achieve comparable results with
  fewer computational resources.

The scoring functions to develop include:

- Guess performance.
- Question quality.
- Answer variation.
- Answerer truthfulness.
- Question humanness.
- Computational efficiency.

### Proposal Next Steps

Currently, we have a rudimentary 20 Questions game set up with one model
playing both the guesser and the answerer. As our next steps, we should allow
multiple models to be loaded and multiple games to be run in sequence to allow
for better data collection. After collecting data for multiple models and
deciding on at least four to move on, we need to collect data for each possible
combination and score each model based on the statistics chosen earlier.

If time and resources permit, we can try to run a larger model and compare it
to the regular-sized models that can run on our own hardware by using Colab or
another server. We could also try an API model to compare how open-source and
proprietary models tackle this game.

Project code: [CSE519-Final-Project](https://github.com/n-man13/CSE519-Final-Project)

## Experimental Setup and Results

### Experimental Setup

We evaluated the performance of LLMs by running 100 20 Questions games with
each. We chose an LLM as our questioner and ran it against other LLMs. We
started by prompting both the questioner and answerer LLMs with contexts
explaining the game and how they should behave in their respective roles.

We had a set of five words from various categories (*penguin*, *bicycle*,
*piano*, *doctor*, and *volcano*) and their explanations. The answerer was
given the context and told to answer based on the questions.

Our main aim was to see how well each model performed at understanding
questions and responding correctly.

We measured metrics such as win rate, average questions used, average guess
score, yes count, and no count. We also measured RAM usage for the questioner
and answerer.

### Pairwise Win Rates

The table shows the questioner win rate for each questioner/answerer
combination.

| Questioner ↓ / Answerer → | Llama 3.2 | Apollo 4B | Thox 8B | Qwen Abliterated 4B |
|---|---:|---:|---:|---:|
| Llama 3.2 | 10% | 40% | 20% | 0% |
| Apollo 4B | 0% | 10% | 10% | 0% |
| Thox 8B | 0% | 0% | 0% | 0% |
| Qwen Abliterated 4B | 0% | 0% | 0% | 0% |

![Questioner winrate](plots/win_rates.png)

## Conclusion
Under our current experimental setup, all of the tested models experienced difficulty solving the five-word version of 20 Questions, with most games reaching the maximum limit of 20 turns without successfully identifying the hidden word. Among the four models evaluated, Llama 3.2 demonstrated the strongest overall performance as a questioner. However, its success varied depending on which model was serving as the answerer, suggesting that the interaction between different models played an important role in determining the outcome of each game. In the larger set of experiments, Apollo appeared to be the most favorable pairing for Llama 3.2, indicating that certain model combinations may be more effective than others when working through a question-and-answer task. Another important observation was that successful guesses were often associated with specific hidden words. This suggests that the difficulty of the target word itself may have influenced the results, rather than performance being determined entirely by the capabilities of the models.

Although these findings provide some insight into how different language models approach the game of 20 Questions, they should be considered preliminary rather than definitive. Several limitations in the experimental design may have affected the overall results. For example, the relatively small vocabulary limited the variety of possible answers, while the low number of games played for certain model pairings made it difficult to determine whether observed differences in performance were consistent. Additionally, the measures used to evaluate humanness and truthfulness may not fully capture the quality of the models' questions or the accuracy of their responses. These limitations make it difficult to draw broader conclusions about how well the models would perform in more complex or varied versions of the game.

Future research could improve upon these experiments by incorporating a larger and more diverse set of hidden words, increasing the number of repeated games for each model pairing, and using more reliable evaluation methods. Testing a wider range of vocabulary would help determine whether certain types of words are consistently more difficult for language models to identify. Similarly, running more games would provide a stronger basis for comparing model performance and identifying meaningful differences between questioners and answerers. It would also be beneficial to develop more accurate measures of question quality, answer accuracy, and overall reasoning ability. By addressing these limitations, future experiments could provide a more complete understanding of how language models approach structured reasoning tasks, how effectively they communicate with one another, and which model combinations are most successful in collaborative problem-solving environments.

## Report Tasks and Ownership

The original markers indicate task ownership: `X` is assigned to your partner,
and `O` is assigned to you. No owner was marked for the conclusion.

| Task | Owner |
|---|---|
| Line graph of increasing parameter count (in billions) versus win rate, humanness, question quality, and truthfulness | Partner (`X`) |
| Matrix of all questioners versus all answerers | You (`O`) |
| Bar chart of response and answer latency for each model | Partner (`X`) |
| Line graph of increasing parameter count (in billions) versus loaded bytes (RAM or VRAM) | You (`O`) |
| Reasons some models failed | Partner (`X`) |
| Future work: limitations of the work and other possible directions | You (`O`) |
| Conclusion | Unassigned |

## References

- Billy. (n.d.). *Billy*. Ollama; Billy. Retrieved November 11, 2026, from
  <https://ollama.com/billy/billy>
- CLiPS. (n.d.). *20Q*. Hugging Face. Retrieved November 12, 2026, from
  <https://huggingface.co/datasets/clips/20Q>
- CohereLabs. (n.d.). *Hugging Face; CohereLabs*. Retrieved November 10, 2026,
  from <https://huggingface.co/CohereLabs/c4ai-command-r-v01>
- DeepSeek-AI. (2025, May 29). *DeepSeek-R1-0528*. Hugging Face.
  <https://huggingface.co/deepseek-ai/DeepSeek-R1-0528>
- Kumar, C. R. S. “Large Language Models (LLM) for Automating 20 Questions
  Game.”
- MoonshotAI. (2026, July 27). *Kimi-K2.6*. Hugging Face.
  <https://huggingface.co/moonshotai/Kimi-K2.6>
- Ollama. (2025, March 5). *Cipher*. Ollama.
  <https://ollama.com/vatistasdim/Cipher>
- SparkLLM. (n.d.). *Spark-X2.5-4B*. Ollama; SparkLLM. Retrieved November 10,
  2026, from <https://ollama.com/SparkLLM/Spark-X2.5-4B>
- Thox-ai. (n.d.). *Thoxhuman-chat-8b*. Ollama; Thox-ai. Retrieved
  November 11, 2026, from
  <https://ollama.com/Thox-ai/thoxhuman-chat-8b>
- *Twenty Questions* (TV series, 1949– ). (n.d.). IMDb.
  <https://www.imdb.com/title/tt0320997/>
- Vanta Research. (n.d.). *Apollo Astralis 4B*. Ollama; Vanta Research.
  Retrieved November 11, 2026, from
  <https://ollama.com/vanta-research/apollo-astralis-4b>
- Xwin-LM-7B-V0.2. (n.d.). Hugging Face. Retrieved November 10, 2026, from
  <https://huggingface.co/Xwin-LM/Xwin-LM-7B-V0.2>
- Zhang, Yizhe, Jiarui Lu, and Navdeep Jaitly. “Probing the multi-turn
  planning capabilities of LLMs via 20 question games.” *Proceedings of the
  62nd Annual Meeting of the Association for Computational Linguistics
  (Volume 1: Long Papers)*, 2024.
- Mongan, Zoe, Luke Sernau, Will Lifferth, Bovard Doerschuk-Tiberi, Ryan
  Holbrook, Will Cukierski, and Addison Howard. (2024). *LLM 20 Questions*.
  Kaggle. Retrieved November 8, 2026, from
  <https://kaggle.com/competitions/llm-20-questions>
