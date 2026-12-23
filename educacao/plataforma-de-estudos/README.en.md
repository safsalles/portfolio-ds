# Gamified Study Platform

*Read in: [Português](README.md)*

**How do you keep someone studying a long syllabus until exam day?** The Gamified Study Platform turns the content of a Brazilian civil service exam into a tower: each floor is a subject, each window is a topic, and the exam sits at the top. The person reads, practices, reviews on the right date and watches their own progress climb.

**[Open the game](https://safsalles.github.io/torre-concurso-iff/)** (in Portuguese) · **[See the code](https://github.com/safsalles/torre-concurso-iff)**

> The project is live under the name **Torre do concurso** ("exam tower"), built for a real civil service exam, and has its own repository. This page only introduces it.

![Home screen: the tower with the subjects on the left and the study menu on the right](docs/inicio-en.png)

*The screenshots use sample progress and generic job names, and were translated for this page; the game itself is in Portuguese.*

## The content

| What it has | How much |
| --- | --- |
| Syllabus topics | 136 |
| Questions with explanations | 1,556 |
| Of these, from past exams by the same examining board | 462, from 21 exams |
| Readings with a check at the end | 124 |

Every question explains why each of its 5 options is right or wrong and shows whether it comes from a past exam or is new.

## Mistakes teach too

The correction does not just give the right answer: it explains the mistake the person made, sums up the rule in plain words and links back to the passage in the reading.

![Correction of a question: the chosen option, the right one and the reason for each](docs/correcao-en.png)

## What brings people back

- **Spaced repetition:** each reading comes back after 1, 3, 7, 15, 30 and 60 days. Failing the check restarts it from the first interval.
- **Visible progress:** the window changes color as the topic is read, practiced and mastered, and the character climbs the tower along with it.
- **Mastery takes time:** getting it right on the same day is not enough. It takes 3 different questions answered correctly on each topic and a review passed at least 7 days after the reading.
- **Three difficulty levels:** from 5 minutes per question and 4 mistakes allowed down to 3 and a half minutes and no mistakes.
- **Full exam:** a 60-question mock exam, with 15 on Portuguese, 15 on legislation and 30 on the specific subjects.

![Study by topic: what to review today and the status of each topic](docs/por_assunto-en.png)

## How it works inside

- **Static site**, in plain JavaScript, published on GitHub Pages. It works on phones and computers.
- **Rules kept apart from the screen:** matches, points, reviews and sync live in their own files and do not depend on the interface.
- **No sign-up:** progress stays in the browser. Anyone who wants to use more than one device pastes a personal key, and sync goes through Supabase, with no name or email.
- **Merging without loss:** if both devices moved forward separately, the best of each one is kept.

## Limitations

- The content covers a single exam. The structure works for another one, but the questions and readings would have to be redone.
- The new questions and the readings were written with the help of artificial intelligence and reviewed. There may still be errors, so each question has a **Dispute** button that removes it from the count.
- Some questions from past exams were adapted, and the question itself says so.
- Results are not measured: the project does not show that players do better on the exam.
- This is a personal study project, not affiliated with the hiring institution or the examining board.

**Tech:** JavaScript, HTML, CSS, Canvas, Supabase (PostgreSQL), GitHub Pages.
