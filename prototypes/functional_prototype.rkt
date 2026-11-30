#lang racket

;; ============================================================
;; Prototype 3 — Functional Programming
;; Voyamesh Functional Activity Recommender
;; ============================================================
;;
;; Filters and ranks activities by maximum cost, preferred category,
;; and minimum rating using small pure functions, higher-order
;; functions (filter, sort, lambda) and no mutable state: every step
;; returns a new list.
;;
;; Advantage: small transformation functions can be tested on their own.
;; Limitation: nested functional expressions are less familiar to
;; developers used to imperative code.
;;
;; Run in DrRacket (prints both test cases) or: raco test functional_prototype.rkt
;; ============================================================

(provide recommend-activities rome-activities)

;; An activity is (list name category cost rating)
(define (activity-name activity) (first activity))
(define (activity-category activity) (second activity))
(define (activity-cost activity) (third activity))
(define (activity-rating activity) (fourth activity))

(define (filter-by-budget activity-list max-cost)
  (filter (lambda (activity)
            (<= (activity-cost activity) max-cost))
          activity-list))

(define (filter-by-category activity-list preferred-category)
  (filter (lambda (activity)
            (string=? (activity-category activity) preferred-category))
          activity-list))

(define (filter-by-rating activity-list minimum-rating)
  (filter (lambda (activity)
            (>= (activity-rating activity) minimum-rating))
          activity-list))

(define (sort-by-rating activity-list)
  (sort activity-list > #:key activity-rating))

(define (recommend-activities activity-list max-cost preferred-category minimum-rating)
  (sort-by-rating
   (filter-by-rating
    (filter-by-category
     (filter-by-budget activity-list max-cost)
     preferred-category)
    minimum-rating)))

;; ------------------------------------------------------------
;; Sample data (same activities as the declarative prototype)
;; ------------------------------------------------------------

(define rome-activities
  '(("Vatican Museums"  "History" 60  4.9)
    ("Colosseum Tour"   "History" 80  4.8)
    ("Roman Forum Walk" "History" 25  4.4)
    ("Catacombs Tour"   "History" 110 4.7)
    ("Cooking Class"    "Food"    90  4.6)
    ("Food Tour"        "Food"    120 4.8)
    ("Gelato Tasting"   "Food"    15  4.3)
    ("Borghese Gallery" "Art"     35  4.8)))

(define (show-names activities)
  (map activity-name activities))

(module+ test
  (require rackunit)

  ;; Test 1: History, max $100, min 4.5 -> Vatican Museums, Colosseum Tour (rating order)
  (check-equal? (show-names (recommend-activities rome-activities 100 "History" 4.5))
                '("Vatican Museums" "Colosseum Tour"))

  ;; Test 2: Food, max $100, min 4.5 -> Cooking Class only ($120 Food Tour excluded)
  (check-equal? (show-names (recommend-activities rome-activities 100 "Food" 4.5))
                '("Cooking Class"))

  ;; Pure functions: the input list is unchanged after filtering.
  (check-equal? (length rome-activities) 8)

  ;; No match returns an empty list.
  (check-equal? (recommend-activities rome-activities 10 "Art" 4.5) '()))

(module+ main
  (printf "History, max $100, min 4.5: ~s\n"
          (show-names (recommend-activities rome-activities 100 "History" 4.5)))
  (printf "Food, max $100, min 4.5:    ~s\n"
          (show-names (recommend-activities rome-activities 100 "Food" 4.5))))
