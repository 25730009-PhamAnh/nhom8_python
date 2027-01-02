-- Chạy file này trong MySQL Workbench hoặc lệnh:
--   mysql -u root -p < quiz_manager/database/schema.sql

CREATE DATABASE IF NOT EXISTS english_dash
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE english_dash;

CREATE TABLE IF NOT EXISTS levels (
    id   INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS topics (
    id   INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS questions (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    level         VARCHAR(20)  NOT NULL,
    topic         VARCHAR(50)  NOT NULL,
    question_text VARCHAR(200) NOT NULL UNIQUE,
    option_1      VARCHAR(45)  NOT NULL,
    option_2      VARCHAR(45)  NOT NULL,
    option_3      VARCHAR(45)  NOT NULL,
    option_4      VARCHAR(45)  NOT NULL,
    correct_index TINYINT      NOT NULL CHECK (correct_index BETWEEN 1 AND 4),
    CONSTRAINT fk_questions_level
        FOREIGN KEY (level) REFERENCES levels(name) ON UPDATE CASCADE,
    CONSTRAINT fk_questions_topic
        FOREIGN KEY (topic) REFERENCES topics(name) ON UPDATE CASCADE
);

INSERT IGNORE INTO levels (name) VALUES ('A1'), ('A2'), ('B1'), ('B2'), ('C1');
INSERT IGNORE INTO topics (name) VALUES ('GRAMMAR'), ('VOCABULARY');

INSERT IGNORE INTO questions
    (level, topic, question_text, option_1, option_2, option_3, option_4, correct_index)
VALUES
    ('A1', 'GRAMMAR', 'She ___ a student.', 'is', 'are', 'am', 'be', 1),
    ('A1', 'VOCABULARY', 'What is the opposite of ''big''?', 'tall', 'small', 'long', 'fast', 2),
    ('A1', 'VOCABULARY', 'What do you say when you meet someone in the morning?', 'Good night', 'Goodbye', 'Good morning', 'Thank you', 3),
    ('A1', 'GRAMMAR', 'I ___ breakfast every day.', 'eats', 'eating', 'ate', 'eat', 4),
    ('A1', 'GRAMMAR', 'My brother ___ two dogs.', 'has', 'have', 'haves', 'having', 1),
    ('A1', 'GRAMMAR', 'There ___ a book on the table.', 'are', 'is', 'be', 'were', 2),
    ('A1', 'GRAMMAR', '___ you like pizza?', 'Does', 'Are', 'Do', 'Is', 3),
    ('A1', 'GRAMMAR', 'This is ___ apple.', 'a', 'any', 'many', 'an', 4),
    ('A1', 'GRAMMAR', 'They ___ from Japan.', 'are', 'is', 'am', 'be', 1),
    ('A1', 'GRAMMAR', 'I ___ TV now.', 'watch', 'am watching', 'watches', 'watched', 2),
    ('A1', 'GRAMMAR', 'Where ___ your mother?', 'are', 'do', 'is', 'does', 3),
    ('A1', 'GRAMMAR', 'She doesn''t ___ coffee.', 'drinks', 'drinking', 'drank', 'drink', 4),
    ('A1', 'VOCABULARY', 'What colour is the sky on a sunny day?', 'blue', 'green', 'black', 'red', 1),
    ('A1', 'VOCABULARY', 'Which word is a fruit?', 'chair', 'banana', 'pencil', 'window', 2),
    ('A1', 'VOCABULARY', 'How many days are there in a week?', 'five', 'ten', 'seven', 'twelve', 3),
    ('A1', 'VOCABULARY', 'A place where you can borrow books is a ___.', 'kitchen', 'garden', 'bakery', 'library', 4),
    ('A1', 'VOCABULARY', 'What is the opposite of ''hot''?', 'cold', 'old', 'new', 'slow', 1),
    ('A1', 'VOCABULARY', 'Which one is a family member?', 'teacher', 'sister', 'doctor', 'driver', 2),
    ('A1', 'VOCABULARY', 'You wear ___ on your feet.', 'gloves', 'hats', 'shoes', 'scarves', 3),
    ('A1', 'VOCABULARY', 'The opposite of ''day'' is ___.', 'week', 'noon', 'year', 'night', 4),
    ('A2', 'GRAMMAR', 'Yesterday I ___ to the market.', 'go', 'went', 'goes', 'going', 2),
    ('A2', 'GRAMMAR', 'She is ___ than her sister.', 'tall', 'tallest', 'taller', 'more tall', 3),
    ('A2', 'VOCABULARY', 'What does ''expensive'' mean?', 'very cheap', 'easy to find', 'hard to carry', 'costing a lot of money', 4),
    ('A2', 'GRAMMAR', 'We ___ watching TV when the phone rang.', 'were', 'are', 'was', 'be', 1),
    ('A2', 'GRAMMAR', 'You ___ smoke in the hospital. It is against the rules.', 'must', 'mustn''t', 'can', 'should', 2),
    ('A2', 'GRAMMAR', 'She is the ___ student in our class.', 'better', 'good', 'best', 'more good', 3),
    ('A2', 'GRAMMAR', 'We are going to ___ our grandparents next weekend.', 'visited', 'visiting', 'visits', 'visit', 4),
    ('A2', 'GRAMMAR', 'How ___ water do you drink every day?', 'much', 'many', 'few', 'a lot', 1),
    ('A2', 'GRAMMAR', 'If you heat ice, it ___.', 'melt', 'melts', 'melted', 'will melting', 2),
    ('A2', 'GRAMMAR', 'He didn''t ___ the homework yesterday.', 'did', 'does', 'do', 'done', 3),
    ('A2', 'GRAMMAR', 'This book is ___ interesting than that one.', 'most', 'much', 'very', 'more', 4),
    ('A2', 'VOCABULARY', 'A person who cooks in a restaurant is a ___.', 'chef', 'pilot', 'nurse', 'farmer', 1),
    ('A2', 'VOCABULARY', 'Which word means ''not the same''?', 'similar', 'different', 'equal', 'alike', 2),
    ('A2', 'VOCABULARY', 'The opposite of ''arrive'' is ___.', 'enter', 'stay', 'leave', 'begin', 3),
    ('A2', 'VOCABULARY', 'What do you use to cut paper?', 'a spoon', 'a brush', 'a mirror', 'a pair of scissors', 4),
    ('A2', 'VOCABULARY', 'I feel ___ because I didn''t sleep last night.', 'tired', 'hungry', 'angry', 'cold', 1),
    ('A2', 'VOCABULARY', 'A ___ is a person who flies an aeroplane.', 'driver', 'pilot', 'waiter', 'dentist', 2),
    ('A2', 'VOCABULARY', 'Which month comes after March?', 'May', 'February', 'April', 'June', 3),
    ('A2', 'VOCABULARY', '''Delicious'' describes food that tastes ___.', 'very bad', 'very hot', 'very old', 'very good', 4),
    ('A2', 'VOCABULARY', 'Which of these is a type of weather?', 'storm', 'pillow', 'carpet', 'ladder', 1),
    ('B1', 'GRAMMAR', 'If it rains tomorrow, we ___ at home.', 'stay', 'stayed', 'will stay', 'would stay', 3),
    ('B1', 'GRAMMAR', 'She has lived here ___ 2015.', 'for', 'from', 'during', 'since', 4),
    ('B1', 'GRAMMAR', 'The report ___ by the manager yesterday.', 'was written', 'wrote', 'has written', 'is writing', 1),
    ('B1', 'VOCABULARY', 'Which word is closest in meaning to ''reduce''?', 'increase', 'decrease', 'repeat', 'explain', 2),
    ('B1', 'GRAMMAR', 'If I ___ you, I would take the job.', 'am', 'will be', 'were', 'have been', 3),
    ('B1', 'GRAMMAR', 'By next year, she ___ her degree.', 'finishes', 'has finished', 'finished', 'will have finished', 4),
    ('B1', 'GRAMMAR', 'She told me she ___ the film the week before.', 'had seen', 'sees', 'will see', 'has seen', 1),
    ('B1', 'GRAMMAR', 'I''m not used to ___ up so early.', 'get', 'getting', 'got', 'gets', 2),
    ('B1', 'GRAMMAR', 'The man ___ lives next door is a doctor.', 'which', 'whose', 'who', 'whom', 3),
    ('B1', 'GRAMMAR', 'I ___ my keys, so I couldn''t open the door.', 'have lost', 'lose', 'was losing', 'had lost', 4),
    ('B1', 'GRAMMAR', 'You don''t have to come, ___?', 'do you', 'don''t you', 'have you', 'are you', 1),
    ('B1', 'VOCABULARY', 'A synonym of ''huge'' is ___.', 'tiny', 'enormous', 'narrow', 'quiet', 2),
    ('B1', 'VOCABULARY', 'If you ''postpone'' a meeting, you ___ it.', 'cancel it and never hold it', 'start it earlier than planned', 'move it to a later time', 'forget that it was planned', 3),
    ('B1', 'VOCABULARY', 'A person you work with is your ___.', 'neighbour', 'relative', 'stranger', 'colleague', 4),
    ('B1', 'VOCABULARY', '''Reliable'' describes someone you can ___.', 'trust', 'avoid', 'copy', 'ignore', 1),
    ('B1', 'VOCABULARY', 'When you ___ a book from a library, you must return it.', 'lend', 'borrow', 'sell', 'lose', 2),
    ('B1', 'VOCABULARY', 'The opposite of ''accept'' is ___.', 'agree', 'allow', 'refuse', 'admit', 3),
    ('B1', 'VOCABULARY', 'A ___ is a long period of dry weather with no rain.', 'flood', 'breeze', 'frost', 'drought', 4),
    ('B1', 'VOCABULARY', 'To ''cancel'' a flight means to ___.', 'decide it will not happen', 'change it to a much faster plane', 'book a better seat for the trip', 'pay extra money for more luggage', 1),
    ('B1', 'VOCABULARY', 'Which word means ''a feeling of being worried about something''?', 'delight', 'anxiety', 'courage', 'patience', 2),
    ('B2', 'GRAMMAR', 'I wish I ___ more time to study last year.', 'have', 'had', 'would have', 'had had', 4),
    ('B2', 'GRAMMAR', 'He suggested ___ a taxi to avoid the traffic.', 'taking', 'to take', 'take', 'took', 1),
    ('B2', 'GRAMMAR', 'By the time we arrived, the film ___.', 'already started', 'had already started', 'has already started', 'was already starting', 2),
    ('B2', 'VOCABULARY', 'Which word means ''unwilling to change your opinion''?', 'flexible', 'generous', 'stubborn', 'curious', 3),
    ('B2', 'GRAMMAR', 'Had I known about the traffic, I ___ earlier.', 'would leave', 'had left', 'left', 'would have left', 4),
    ('B2', 'GRAMMAR', 'She is said ___ the best surgeon in the country.', 'to be', 'being', 'be', 'to being', 1),
    ('B2', 'GRAMMAR', 'The more you practise, ___ you become.', 'better', 'the better', 'the best', 'best', 2),
    ('B2', 'GRAMMAR', 'Despite ___ hard, he failed the exam.', 'he studied', 'to study', 'studying', 'studied', 3),
    ('B2', 'GRAMMAR', 'No sooner had we sat down ___ the music started.', 'when', 'then', 'that', 'than', 4),
    ('B2', 'GRAMMAR', 'She denied ___ the money.', 'taking', 'to take', 'take', 'took', 1),
    ('B2', 'GRAMMAR', 'If only I ___ harder when I was at school!', 'studied', 'had studied', 'study', 'would study', 2),
    ('B2', 'VOCABULARY', 'A person who is ''ambitious'' has a strong desire to ___.', 'relax', 'hide', 'succeed', 'obey', 3),
    ('B2', 'VOCABULARY', 'To ''overcome'' a problem means to ___ it.', 'ignore it and hope it disappears', 'make it bigger than before', 'explain it to everyone twice', 'deal with it successfully', 4),
    ('B2', 'VOCABULARY', 'Which word is closest in meaning to ''reluctant''?', 'unwilling', 'eager', 'careful', 'lucky', 1),
    ('B2', 'VOCABULARY', 'A ''deadline'' is ___.', 'a line drawn on a map to show borders', 'the time by which something must be finished', 'a long queue of people waiting to enter', 'a short break taken in the middle of work', 2),
    ('B2', 'VOCABULARY', 'If an event is ''inevitable'', it ___.', 'is very unlikely', 'happens every day', 'cannot be avoided', 'is always dangerous', 3),
    ('B2', 'VOCABULARY', 'To ''inherit'' something means to ___ it from someone who has died.', 'steal', 'design', 'repair', 'receive', 4),
    ('B2', 'VOCABULARY', 'Which word means ''happening once a year''?', 'annual', 'monthly', 'weekly', 'daily', 1),
    ('B2', 'VOCABULARY', 'A ''pessimist'' is someone who ___.', 'always laughs', 'expects the worst', 'never sleeps', 'loves taking risks', 2),
    ('B2', 'VOCABULARY', 'To ''hesitate'' means to ___ before doing something.', 'hurry', 'shout', 'pause', 'agree', 3),
    ('C1', 'GRAMMAR', 'Not only ___ late, but he also forgot the documents.', 'did he arrive', 'he arrived', 'he did arrive', 'arrived he', 1),
    ('C1', 'VOCABULARY', 'The committee''s decision was ___ by a lack of evidence.', 'underlined', 'undermined', 'undertaken', 'underestimated', 2),
    ('C1', 'GRAMMAR', 'Which sentence is correct?', 'Hardly she had left when the phone rang.', 'Hardly had she left than the phone rang.', 'Hardly had she left when the phone rang.', 'Hardly she left when did the phone ring.', 3),
    ('C1', 'VOCABULARY', '''Ubiquitous'' most nearly means:', 'rare', 'dangerous', 'ancient', 'found everywhere', 4),
    ('C1', 'GRAMMAR', 'Rarely ___ such a talented young pianist.', 'have I seen', 'I have seen', 'I saw', 'seen I', 1),
    ('C1', 'GRAMMAR', 'It is high time the government ___ action.', 'takes', 'took', 'will take', 'take', 2),
    ('C1', 'GRAMMAR', 'Had it not been for your advice, we ___ a terrible mistake.', 'will make', 'made', 'would have made', 'would make', 3),
    ('C1', 'GRAMMAR', 'Under no circumstances ___ the door be left unlocked.', 'does', 'is', 'has', 'should', 4),
    ('C1', 'GRAMMAR', 'The proposal, ___ details were kept secret, caused controversy.', 'whose', 'which', 'that', 'of which', 1),
    ('C1', 'GRAMMAR', 'She would sooner ___ than apologise.', 'resigns', 'resign', 'resigned', 'resigning', 2),
    ('C1', 'GRAMMAR', 'Such was the noise ___ nobody could sleep.', 'than', 'as', 'that', 'which', 3),
    ('C1', 'GRAMMAR', 'Little ___ he know that the decision would change his life.', 'does', 'had', 'was', 'did', 4),
    ('C1', 'VOCABULARY', 'A ''meticulous'' worker pays great attention to ___.', 'detail', 'money', 'praise', 'holidays', 1),
    ('C1', 'VOCABULARY', 'Which phrase is closest in meaning to ''scrutinise''?', 'ignore completely', 'examine closely', 'admire openly', 'copy exactly', 2),
    ('C1', 'VOCABULARY', 'A ''candid'' opinion is one that is ___.', 'kept secret', 'copied from others', 'honest and direct', 'extremely short', 3),
    ('C1', 'VOCABULARY', 'To ''mitigate'' the effects of a crisis means to ___ them.', 'predict them exactly', 'make them worse', 'hide them from the public', 'make them less severe', 4),
    ('C1', 'VOCABULARY', '''Ephemeral'' describes something that lasts ___.', 'a very short time', 'for centuries', 'only in winter', 'for ever', 1),
    ('C1', 'VOCABULARY', 'A ''dilemma'' is a situation in which you must ___.', 'wait for someone else to decide for you', 'choose between two difficult options', 'repeat the same task many times', 'refuse to make any decision at all', 2),
    ('C1', 'VOCABULARY', 'Which word best describes someone who is ''gullible''?', 'very angry', 'extremely rich', 'easily tricked', 'always late', 3),
    ('C1', 'VOCABULARY', 'If a plan is ''feasible'', it is ___.', 'very dangerous', 'too expensive', 'already finished', 'possible to do', 4);
