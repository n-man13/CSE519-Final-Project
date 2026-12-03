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

### Win rate and Truthfulness

In order to investigate the effects of model parameter size on the models’ performance we looked into truthfulness and win rates. Truthfulness measures how truthful the answerer was when it comes to answering questions, as to not mislead the questioning model. 

In the figure above, the truthfulness rate (shown as a percentage for better readability) runs on a scale of 0 to 100 percent, 0% being completely untruthful, and 100% being completely truthful.

It seems that there is no direct relation between truthfulness and parameter size. With Gemma3 (1 Billion parameters) we start off with a truthfulness of about 59%, as we progress to Llama3.2 (2 Billion parameters), it decreases to around 52%, followed by and increase with Cipher (3.2 Billion parameters), though this was still less than Gemma3. With Apollo (4 Billion parameters) we see a substantial increase, with truthfulness reaching 69% followed by a significant fall to 51.7% with Thox Human (8 Billion parameters) . This fluctuation indicates that an increase in model size doesn’t translate to better truthfulness. It seems that it has more to do with how the model was trained. 

Our win rates start off at 5% for 1 Billion parameters, then we go down to 1.7% for 2 Billion parameters, 2% for 3.2 Billion parameters, 12.5% for 4 Billion parameters and finally 7.5% for 8 billion parameters. Our win rates follow a similar trend to truthfulness. Although our win rates are quite low, they are enough to draw a confident conclusion.  

As truthfulness impacts win rates, we wanted to investigate how significant the relationship between a model's truthfulness and the game’s win rate is. Naturally, we hypothesized that the more truthful a model is in answering the questions, the easier it is for the answering model to narrow its search down. This is clearly visible in the figure above. As the truthfulness increases or decreases, the win rate of the game increases or decreases respectively. This trend proves that this relationship is significant and truthfulness and a game’s win rate are positively correlated. The Pearson correlation coefficient between truthfulness and the game’s win rate is 0.689, (decently positive). 

### Humanness and Question Quality

How human a question posed by an LLM sounds and the quality of their question is something quite subjective and there are a variety of methods that can be used to measure these. We believe our definitions (stated earlier) do a fairly decent job and give us a fair sense of direction. Both metrics (Humanness rate and Question Quality rate) are on a scale of 0 to 100 percent, (displayed as a percentage) 0% being un-human / low question quality, and 100% being human / high question quality.

The results indicate that neither humanness nor question quality are linked to parameter size. For humanness we start off at 79.5% with Gemma (for 1 Billion parameters) which increases to 88.9% with Llama (for 2 Billion parameters), however, after this, it dramatically decreases for Cipher, going down to 33.8%. With Apollo (4 Billion parameters), we see an increase (although still lower than Llama) to about 64%. For Thox (8 Billion parameters), we see a significant increase to 85%. 

For question quality, we start off with 72.2% for 1 billion parameters, shooting up to 92.1% for 2 billion parameters, then reducing to 86% for 4 billion parameters and slightly increasing to 84.6% for 8 billion parameters.

An important observation here is that question quality and humanness are independent of each other and none show a particular correlation with parameter size.

Our expectation was for Thox to perform the best specially for humanness as it was specifically trained to sound more human and to emulate natural human speech, and it had 8 billion parameters (the highest of any of our models). However, Llama seemed to excel, not only in humanness, but even question quality. This goes to show that a more robust, well trained model with fewer parameters could outperform a bigger model (with more parameters) even if it was specifically trained to have a certain trait.

Note: Cipher question quality data was not available because often RAM was limited, so, unfortunately, in order to successfully run the tests we sometimes had to emit certain metrics in order to keep the experiment running. We also felt that imputing this value would paint an inaccurate picture as with other models there was no clear trend with increasing parameter size or humanness.

### Response Latency

Our experiments also involved measuring latency for both questioning and answering. A general trend we observed was that questioning latency was always higher than answering latency. This is explainable, as for questioning, the model has to come up with an entire sentence and ensure that it conforms to the task and narrows its search down. This takes alot more computing power and CPU/GPU cycles resulting in a higher latency. On the other hand, answering simply involves coming up with a yes/no answer based on a known subject explaining lower latencies. A surprising outlier here was Llama3.2, which had a significantly higher answering latency relative to its questioning latency.

One informed speculation that might explain this is that Llama is a more robust model that keeps the data for the entire game (along with computations it made) cached in memory, it goes through all of that data along with the question posed to determine its simple yes/no answer. Questioning however, depends more on the recent responses than the question which narrows down the next question to be asked. Also, with generative tasks like questioning, the model has more freedom and is less restricted to a specific set of responses, it just has to take its previous questions and their responses into account. 
The latency results for Cipher were particularly interesting as the gap between its answering latency (0.08s) and questioning latency (8.8s) was particularly striking. It could be attributed to the model using little past cached data to determine its yes/no response.

Apollo had the highest latencies for both questioning and answering. Which means that it was referring to old cache data more often, widening its context. This also explains its higher answering win rate (12.5%), the highest of all the models we tested. 

In line with our expectations smaller models like Gemma3 (1 Billion Parameters) and Llama3.2 (2 Billion Parameters) had lower latencies compared to bigger models. Smaller models are faster since they take in less data (as an input), and thus carry out less computations. Some larger models were just a bit slower than smaller ones, which goes to show that parameter size isn’t a holistically accurate  determiner of latency. The complexity of the model and its training also impact this metric.

### Models that Failed

For some of the models we identified as fit for 20 questions, we came across some that didn’t respond well to the prompts in our experiments. Most notably, they did not respond with a Yes/No response regardless of how strict we made our initial prompt. We gave each model three attempts to correct its response, although these models were incapable of that. Billy, a more lightweight model would always include an explanation of why it gave its yes/no answer despite altering our prompt. Xwinlm would begin arguing that the questions posed by the questioning model were not good enough or contained irrelevant information. Spark displayed similar behaviour. A reason for this could be that Spark is more optimized for reasoning and logic, so it always outputs its reason along with its answer. We tried to run experiments with the Command-r model, however, its size (19 GB) was quite large and it was utilizing a substantially high amount of RAM. With our limited compute resources, it wasn't feasible to run experiments with it.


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

### Model Parameters and Loaded Memory

The scatter plot compares each model's parameter count, reported in its Ollama
metadata, with its median peak loaded memory across questioner and answerer
roles. The measured memory includes runtime overhead and can differ from the
model's parameter count alone.

![Model parameters compared with loaded memory](plots/01_wsl-pairwise-4models-10-seed519-nothink512_parameters_vs_loaded_memory.png)

## Future Work

There are several ways we could expand on this project in the future. One thing
we would like to do is increase the selection of subjects used in the games.
We could also try having the answerer generate its own subject instead of
relying on a list of pregenerated answers. This would make the games less
predictable and allow for a wider variety of questions and topics.

Another improvement would be to test more models, including larger and paid
models, to see how they compare with the smaller models we ran locally. If we
had more time, adding a human baseline would also be interesting. This would
allow us to see how well the AI models perform compared to actual people
playing 20 Questions.

We could also experiment with additional evaluation metrics. For example, a
question efficiency metric could measure how many possible topics are
eliminated by each question and answer. This would help us determine which
questions are actually useful for narrowing down the possible answers, rather
than simply measuring whether a question sounds natural or follows the
expected format.

## Conclusion
Our experiments showed that all of our models struggled with the 20 Questions game,
with most games reaching the 20-question limit without correctly identifying
the hidden word. Out of the models we tested, Llama 3.2 performed the best as a
questioner, although its success depended heavily on which model it was playing
against. Its best results came when paired with Apollo 4B, suggesting that some
model combinations work better together than others. We also noticed that
certain hidden words were guessed more successfully than others. This could
mean that the difficulty of the word itself played a role in the results,
rather than the outcome depending entirely on which models were being used.

There were several limitations to our experiments that may have affected the
results. One of the biggest was the small selection of only five hidden words.
With such a limited selection, it is difficult to tell whether the models would
perform similarly with a wider range of objects, people, and concepts. The
number of games played for each pairing was also relatively small, making it
harder to determine whether the differences in win rates were significant or
simply due to chance. Another limitation was how we measured question quality
and humanness. Our scoring methods gave us a way to compare the models, but
they could not fully capture whether a question was actually useful or whether
it sounded natural to a human player.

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
