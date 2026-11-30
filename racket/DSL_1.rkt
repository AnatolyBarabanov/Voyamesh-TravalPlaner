#lang racket
;; ============================================================
;; VOYAMESH SYSTEMS — DSL #1 — Trip Preference DSL
;; ============================================================
;;
;; Submission copy for Step 8 ("Two DrRacket Files").
;; Represents a traveler's preferences (interests, maximum activity cost,
;; minimum rating, travel pace, priorities) for the recommendation engine.
;;
;; How to use in DrRacket:
;;   Open this file and press Run  -> runs the example program and
;;                                    prints the result and its JSON.
;;   raco test DSL_1.rkt            -> runs the rackunit tests below.
;;
;; The web application uses the identical interpreter in
;; racket/trip_preference_dsl.rkt (tests/test_prototypes.py checks they match).
;; ============================================================

(require json)

(provide
 interpret-trip-preferences
 preferences->json)

;; ============================================================
;; VOYAMESH TRIP PREFERENCE DSL
;; ============================================================
;;
;; Purpose:
;; Represent traveler preferences using a small
;; domain-specific language designed for Voyamesh.
;;
;; Example:
;;
;; (trip-preferences
;;   (interests Art History Food)
;;   (max-activity-cost 75)
;;   (minimum-rating 4.0)
;;   (pace relaxed)
;;   (priority Food)
;;   (priority Art))
;;
;; The interpreter converts the DSL into structured
;; preference data that Voyamesh can use.
;; ============================================================


;; ============================================================
;; VALID VALUES
;; ============================================================

(define valid-paces
  '(relaxed balanced active))


;; ============================================================
;; HELPER FUNCTIONS
;; ============================================================

(define (normalize-symbol value)
  (string-downcase
   (symbol->string value)))


(define (valid-pace? value)
  (and
   (symbol? value)
   (member value valid-paces)))


(define (valid-nonnegative-number? value)
  (and
   (number? value)
   (>= value 0)))


(define (valid-rating? value)
  (and
   (number? value)
   (>= value 0)
   (<= value 5)))


;; ============================================================
;; DSL RULE PARSERS
;; ============================================================

(define (parse-interests rule)

  (define values
    (rest rule))

  (if (andmap symbol? values)

      (map symbol->string values)

      (error
       'trip-preferences
       "interests must contain names such as Art, Food, or History")))


(define (parse-max-cost rule)

  (if (= (length rule) 2)

      (let ([value (second rule)])

        (if (valid-nonnegative-number? value)

            value

            (error
             'trip-preferences
             "max-activity-cost must be a nonnegative number")))

      (error
       'trip-preferences
       "max-activity-cost requires exactly one value")))


(define (parse-min-rating rule)

  (if (= (length rule) 2)

      (let ([value (second rule)])

        (if (valid-rating? value)

            value

            (error
             'trip-preferences
             "minimum-rating must be between 0 and 5")))

      (error
       'trip-preferences
       "minimum-rating requires exactly one value")))


(define (parse-pace rule)

  (if (= (length rule) 2)

      (let ([value (second rule)])

        (if (valid-pace? value)

            (symbol->string value)

            (error
             'trip-preferences
             "pace must be relaxed, balanced, or active")))

      (error
       'trip-preferences
       "pace requires exactly one value")))


(define (parse-priority rule)

  (if (= (length rule) 2)

      (let ([value (second rule)])

        (if (symbol? value)

            (symbol->string value)

            (error
             'trip-preferences
             "priority must contain a category name")))

      (error
       'trip-preferences
       "priority requires exactly one value")))


;; ============================================================
;; RULE TYPE CHECKS
;; ============================================================

(define (rule-name rule)

  (if (and
       (list? rule)
       (not (empty? rule))
       (symbol? (first rule)))

      (first rule)

      (error
       'trip-preferences
       "invalid DSL rule")))


;; ============================================================
;; FIND RULE
;; ============================================================

(define (find-rule name rules)

  (findf
   (lambda (rule)

     (equal?
      (rule-name rule)
      name))

   rules))


;; ============================================================
;; FIND MULTIPLE RULES
;; ============================================================

(define (find-rules name rules)

  (filter
   (lambda (rule)

     (equal?
      (rule-name rule)
      name))

   rules))


;; ============================================================
;; DEFAULT VALUES
;; ============================================================

(define default-max-activity-cost
  #f)

(define default-minimum-rating
  0)

(define default-pace
  "balanced")


;; ============================================================
;; INTERPRETER
;; ============================================================

(define (interpret-trip-preferences program)

  ;; ----------------------------------------------------------
  ;; Validate outer DSL structure
  ;; ----------------------------------------------------------

  (unless
      (and
       (list? program)
       (not (empty? program))
       (equal?
        (first program)
        'trip-preferences))

    (error
     'trip-preferences
     "program must begin with trip-preferences"))

  ;; ----------------------------------------------------------
  ;; Get rules
  ;; ----------------------------------------------------------

  (define rules
    (rest program))

  ;; ----------------------------------------------------------
  ;; Validate known rule names
  ;; ----------------------------------------------------------

  (for-each

   (lambda (rule)

     (define name
       (rule-name rule))

     (unless
         (member
          name
          '(interests
            max-activity-cost
            minimum-rating
            pace
            priority))

       (error
        'trip-preferences
        (format
         "unknown DSL rule: ~a"
         name))))

   rules)

  ;; ----------------------------------------------------------
  ;; Find each type of rule
  ;; ----------------------------------------------------------

  (define interests-rule
    (find-rule
     'interests
     rules))

  (define max-cost-rule
    (find-rule
     'max-activity-cost
     rules))

  (define rating-rule
    (find-rule
     'minimum-rating
     rules))

  (define pace-rule
    (find-rule
     'pace
     rules))

  (define priority-rules
    (find-rules
     'priority
     rules))

  ;; ----------------------------------------------------------
  ;; Interpret rules
  ;; ----------------------------------------------------------

  (define interests
    (if interests-rule

        (parse-interests
         interests-rule)

        '()))

  (define max-cost
    (if max-cost-rule

        (parse-max-cost
         max-cost-rule)

        default-max-activity-cost))

  (define minimum-rating
    (if rating-rule

        (parse-min-rating
         rating-rule)

        default-minimum-rating))

  (define pace
    (if pace-rule

        (parse-pace
         pace-rule)

        default-pace))

  (define priorities
    (map
     parse-priority
     priority-rules))

  ;; ----------------------------------------------------------
  ;; Produce structured result
  ;; ----------------------------------------------------------

  (hash
   'interests
   interests

   'max_activity_cost
   max-cost

   'min_rating
   minimum-rating

   'travel_pace
   pace

   'priorities
   priorities))


;; ============================================================
;; DSL EXAMPLE
;; ============================================================

(define example-trip-preferences

  '(trip-preferences

     (interests
      Art
      History
      Food)

     (max-activity-cost
      75)

     (minimum-rating
      4.0)

     (pace
      relaxed)

     (priority
      Food)

     (priority
      Art)))


;; ============================================================
;; DISPLAY DSL RESULT
;; ============================================================

(define (display-preferences preferences)

  (displayln
   "Voyamesh Trip Preference DSL")

  (displayln
   "----------------------------")

  (printf
   "Interests: ~a\n"
   (hash-ref
    preferences
    'interests))

  (printf
   "Maximum Activity Cost: ~a\n"
   (hash-ref
    preferences
    'max_activity_cost))

  (printf
   "Minimum Rating: ~a\n"
   (hash-ref
    preferences
    'min_rating))

  (printf
   "Travel Pace: ~a\n"
   (hash-ref
    preferences
    'travel_pace))

  (printf
   "Priorities: ~a\n"
   (hash-ref
    preferences
    'priorities)))


;; ============================================================
;; JSON OUTPUT
;; ============================================================

(define (preferences->json preferences)

  (jsexpr->string
   preferences))


;; ============================================================
;; TESTS
;; ============================================================

(module+ test

  (require rackunit)

  ;; ----------------------------------------------------------
  ;; Basic interpretation
  ;; ----------------------------------------------------------

  (define result

    (interpret-trip-preferences
     example-trip-preferences))

  (check-equal?

   (hash-ref
    result
    'interests)

   '("Art"
     "History"
     "Food"))

  (check-equal?

   (hash-ref
    result
    'max_activity_cost)

   75)

  (check-equal?

   (hash-ref
    result
    'min_rating)

   4.0)

  (check-equal?

   (hash-ref
    result
    'travel_pace)

   "relaxed")

  (check-equal?

   (hash-ref
    result
    'priorities)

   '("Food"
     "Art"))

  ;; ----------------------------------------------------------
  ;; Defaults
  ;; ----------------------------------------------------------

  (define default-result

    (interpret-trip-preferences

     '(trip-preferences
       (interests Nature))))

  (check-equal?

   (hash-ref
    default-result
    'interests)

   '("Nature"))

  (check-equal?

   (hash-ref
    default-result
    'min_rating)

   0)

  (check-equal?

   (hash-ref
    default-result
    'travel_pace)

   "balanced")

  ;; ----------------------------------------------------------
  ;; Invalid rating
  ;; ----------------------------------------------------------

  (check-exn

   exn:fail?

   (lambda ()

     (interpret-trip-preferences

      '(trip-preferences
        (minimum-rating 7)))))

  ;; ----------------------------------------------------------
  ;; Invalid pace
  ;; ----------------------------------------------------------

  (check-exn

   exn:fail?

   (lambda ()

     (interpret-trip-preferences

      '(trip-preferences
        (pace extremely-fast)))))

  ;; ----------------------------------------------------------
  ;; Unknown rule
  ;; ----------------------------------------------------------

  (check-exn

   exn:fail?

   (lambda ()

     (interpret-trip-preferences

      '(trip-preferences
        (favorite-airline VoyameshAir))))))


;; ============================================================
;; MAIN
;; ============================================================

(module+ main

  (define result

    (interpret-trip-preferences
     example-trip-preferences))

  (display-preferences
   result)

  (newline)

  (displayln
   "JSON:")

  (displayln
   (preferences->json
    result)))